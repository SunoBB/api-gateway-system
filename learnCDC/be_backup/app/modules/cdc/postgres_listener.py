
import asyncio
import json
from typing import Dict, Optional

import asyncpg

from app.core.cdc import CDCEvent, CDCHandler
from app.core.logger import logger


class PostgresListener:
    """PostgreSQL LISTEN/NOTIFY listener"""
    
    def __init__(self, db_url: str, channel: str = "db_changes"):
        self.db_url = db_url
        self.channel = channel
        self.connection: Optional[asyncpg.Connection] = None
        self.running = False
        self.handlers: Dict[str, CDCHandler] = {}
        
    def register_handler(self, table_name: str, handler: CDCHandler):
        """Đăng ký handler cho table"""
        self.handlers[table_name] = handler
        logger.info(f"Registered handler for table: {table_name}")
        
    async def start(self):
        """Kết nối và bắt đầu listen"""
        try:
            # Parse URL (remove +asyncpg suffix nếu có)
            url = self.db_url.replace('+asyncpg', '')
            
            self.connection = await asyncpg.connect(url)

            # Listen to channel
            await self.connection.add_listener(self.channel, self._on_notification)
            
            self.running = True
            logger.info(f"PostgreSQL Listener started on channel: {self.channel}")
            
        except Exception as e:
            logger.error(f"Failed to start listener: {e}", exc_info=True)
            raise
    
    async def stop(self):
        """Dừng listener"""
        self.running = False
        if self.connection:
            await self.connection.close()
            logger.info("PostgreSQL Listener stopped")
    
    async def _on_notification(self, conn, pid, channel, payload):
        """Xử lý notification từ PostgreSQL"""
        try:
            data = json.loads(payload)

            event = self._to_cdc_event(data)
            if not event:
                logger.debug("CDC Event ignored due to invalid payload")
                return

            logger.info(f"CDC Event: table={event.table}, op={event.operation}")

            # Tìm handler
            handler = self.handlers.get(event.table)
            if handler:
                await handler.handle(event)
            else:
                logger.debug(f"No handler for table: {event.table}")
                
        except Exception as e:
            logger.error(f"Error handling notification: {e}", exc_info=True)

    def _to_cdc_event(self, payload: Dict) -> Optional[CDCEvent]:
        op_map = {
            "INSERT": "c",
            "UPDATE": "u",
            "DELETE": "d",
        }
        op = op_map.get(payload.get("operation"))
        table = payload.get("table", "")

        if not op or not table:
            logger.debug(f"Invalid CDC payload: {payload}")
            return None

        raw_event = {
            "payload": {
                "op": op,
                "source": {"table": table},
                "before": payload.get("before"),
                "after": payload.get("after"),
                "ts_ms": payload.get("timestamp"),
            }
        }
        return CDCEvent(raw_event)
    
    async def keep_alive(self):
        """Keep connection alive"""
        while self.running:
            await asyncio.sleep(60)
