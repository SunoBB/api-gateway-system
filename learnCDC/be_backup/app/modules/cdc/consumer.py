from aiokafka import AIOKafkaConsumer
import json
import asyncio
from typing import Dict, Optional
from app.core.logger import logger
from app.core.cdc import CDCEvent, CDCHandler
from .config import cdc_settings


class CDCConsumer:
    def __init__(self):
        """
        Khoi tao CDC consumer va cac handler.

        Tra ve:
            None
        """
        self.consumer: Optional[AIOKafkaConsumer] = None
        self.running = False
        self.handlers: Dict[str, CDCHandler] = {}
        
    def register_handler(self, table_name: str, handler: CDCHandler):
        """
        Dang ky handler cho mot bang cu the.

        Tra ve:
            None
        """
        self.handlers[table_name] = handler
        logger.info(f"Registered handler for table: {table_name}")
        
    async def start(self):
        """
        Khoi dong Kafka consumer.

        Tra ve:
            None
        """
        if not cdc_settings.CDC_ENABLED:
            logger.info("CDC is disabled in config")
            return
            
        self.consumer = AIOKafkaConsumer(
            *cdc_settings.KAFKA_TOPICS,
            bootstrap_servers=cdc_settings.KAFKA_BOOTSTRAP_SERVERS,
            group_id=cdc_settings.KAFKA_GROUP_ID,
            auto_offset_reset='earliest',
            enable_auto_commit=True,
            auto_commit_interval_ms=cdc_settings.KAFKA_AUTO_COMMIT_INTERVAL_MS,
            max_poll_records=cdc_settings.KAFKA_MAX_POLL_RECORDS,
            session_timeout_ms=cdc_settings.KAFKA_SESSION_TIMEOUT_MS,
            value_deserializer=lambda m: json.loads(m.decode('utf-8'))
        )
        
        await self.consumer.start()
        self.running = True
        logger.info(f"CDC Consumer started, topics: {cdc_settings.KAFKA_TOPICS}")
        
    async def stop(self):
        """
        Dung Kafka consumer.

        Tra ve:
            None
        """
        self.running = False
        if self.consumer:
            await self.consumer.stop()
            logger.info("CDC Consumer stopped")
    
    async def consume(self):
        """
        Vong lap chinh de tieu thu message.

        Tra ve:
            None
        """
        try:
            async for msg in self.consumer:
                try:
                    await self._process_message(msg)
                except Exception as e:
                    logger.error(f"Error processing message: {e}", exc_info=True)
        except Exception as e:
            logger.error(f"Consumer error: {e}", exc_info=True)
            raise
    
    async def _process_message(self, msg):
        """
        Xu ly mot message CDC.

        Tra ve:
            None
        """
        event = CDCEvent(msg.value)
        
        logger.info(f"CDC Event: table={event.table}, op={event.operation}")
        
        handler = self.handlers.get(event.table)
        if not handler:
            logger.debug(f"No handler for table: {event.table}")
            return
        
        await handler.handle(event)
