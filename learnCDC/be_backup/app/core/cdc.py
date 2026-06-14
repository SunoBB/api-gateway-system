from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from enum import Enum

class CDCOperation(Enum):
    """Cac loai thao tac CDC."""
    CREATE = "c"
    UPDATE = "u"
    DELETE = "d"
    READ = "r"  # Initial snapshot

class CDCEvent:
    """Su kien CDC chuan hoa tu Debezium."""
    def __init__(self, raw_event: Dict[str, Any]):
        """
        Khoi tao su kien CDC tu raw payload.

        Tra ve:
            None
        """
        self.raw = raw_event
        payload = raw_event.get('payload', {})
        self.operation = self._parse_operation(payload.get('op'))
        self.table = self._parse_table(payload.get('source', {}))
        self.before = payload.get('before')
        self.after = payload.get('after')
        self.timestamp = payload.get('ts_ms')
        
    def _parse_operation(self, op: str) -> Optional[CDCOperation]:
        """
        Chuyen doi ma thao tac sang CDCOperation.

        Tra ve:
            CDCOperation | None: Loai thao tac hoac None.
        """
        try:
            return CDCOperation(op) if op else None
        except ValueError:
            return None
    
    def _parse_table(self, source: Dict) -> str:
        """
        Lay ten bang tu thong tin source.

        Tra ve:
            str: Ten bang.
        """
        return source.get('table', '')
    
    def get_changed_fields(self) -> Dict[str, tuple]:
        """
        Lay cac truong bi thay doi trong su kien.

        Tra ve:
            dict: {field: (old_value, new_value)}.
        """
        if not self.before or not self.after:
            return {}
        
        changed = {}
        for key in self.after.keys():
            if self.before.get(key) != self.after.get(key):
                changed[key] = (self.before.get(key), self.after.get(key))
        return changed
    
    def __repr__(self) -> str:
        """
        Tra ve chuoi dai dien cho CDCEvent.

        Tra ve:
            str: Chuoi mo ta su kien.
        """
        return f"CDCEvent(table={self.table}, op={self.operation}, ts={self.timestamp})"

class CDCHandler(ABC):
    """Lop co so cho CDC handler."""
    
    @abstractmethod
    async def handle_create(self, event: CDCEvent) -> None:
        """
        Xu ly su kien CREATE.

        Tra ve:
            None
        """
        pass
    
    @abstractmethod
    async def handle_update(self, event: CDCEvent) -> None:
        """
        Xu ly su kien UPDATE.

        Tra ve:
            None
        """
        pass
    
    @abstractmethod
    async def handle_delete(self, event: CDCEvent) -> None:
        """
        Xu ly su kien DELETE.

        Tra ve:
            None
        """
        pass
    
    async def handle(self, event: CDCEvent) -> None:
        """
        Dinh tuyen su kien den handler phu hop.

        Tra ve:
            None
        """
        if event.operation == CDCOperation.CREATE:
            await self.handle_create(event)
        elif event.operation == CDCOperation.UPDATE:
            await self.handle_update(event)
        elif event.operation == CDCOperation.DELETE:
            await self.handle_delete(event)
