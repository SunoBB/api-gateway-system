import time  
from collections import OrderedDict  
from dataclasses import dataclass  


@dataclass  # simple cache entry
class CacheEntry:  # stored response data
    expires_at: float  # expiry time
    status_code: int  # HTTP status
    headers: dict[str, str]  # response headers
    body: bytes  # response body


class TTLCache:  # in-memory TTL cache
    def __init__(
        self,                      # instance cache
        max_items: int,            # so luong entry toi da
        ttl_seconds: int,          # thoi gian het han mac dinh
    ) -> None:
        """
        Khoi tao bo nho dem TTL trong RAM.

        Tra ve:
            None
        """
        self.max_items = max_items                             # gioi han entry
        self.ttl_seconds = ttl_seconds                         # TTL mac dinh
        self._store: OrderedDict[str, CacheEntry] = OrderedDict()  # noi luu tru

    def get(
        self,                 # instance cache
        key: str,             # khoa cache
    ) -> CacheEntry | None:
        """
        Lay entry tu cache theo khoa.

        Tra ve:
            CacheEntry | None: entry hop le hoac None neu khong ton tai/het han.
        """
        entry = self._store.get(key)                           # tim entry
        if not entry:                                          # miss
            return None                                        # khong co entry
        if entry.expires_at < time.monotonic():                # het han
            self._store.pop(key, None)                         # xoa entry het han
            return None                                        # coi nhu miss
        self._store.move_to_end(key)                           # cap nhat LRU
        return entry                                           # tra ve hit

    def set(  # write cache
        self,                           # instance cache
        key: str,                       # khoa cache
        status_code: int,               # ma trang thai
        headers: dict[str, str],        # header response
        body: bytes,                    # body response
        *,                              # chi cho phep keyword
        ttl_seconds: int | None = None, # ghi de TTL
    ) -> None:
        """
        Luu entry vao cache va thuc hien LRU eviction neu vuot gioi han.

        Tra ve:
            None
        """
        ttl = ttl_seconds if ttl_seconds is not None else self.ttl_seconds  # chon TTL
        expires_at = time.monotonic() + ttl                  # tinh thoi diem het han
        self._store[key] = CacheEntry(                       # luu entry
            expires_at,
            status_code,
            headers,
            body,
        )
        self._store.move_to_end(key)                         # cap nhat LRU
        while len(self._store) > self.max_items:             # gioi han kich thuoc
            self._store.popitem(last=False)                  # loai entry cu

    def stats(self) -> dict[str, int]:  # cache stats
        """
        Tong hop thong ke nhanh ve cache.

        Tra ve:
            dict: So luong entry hien tai va gioi han toi da.
        """
        return {  # tra ve thong ke
            "items": len(self._store),
            "max_items": self.max_items,
        }
