from app.core.cdc import CDCHandler, CDCEvent
from app.core.logger import logger



class BaseHandler(CDCHandler):
    """Base implementation with logging"""
    
    async def handle_create(self, event: CDCEvent):
        logger.info(f"CREATE: {event.table} - {event.after}")
    
    async def handle_update(self, event: CDCEvent):
        changed = event.get_changed_fields()
        logger.info(f"UPDATE: {event.table} - changed: {list(changed.keys())}")
    
    async def handle_delete(self, event: CDCEvent):
        logger.info(f"DELETE: {event.table} - {event.before}")
