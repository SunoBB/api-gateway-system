import time  
from collections import deque  
from typing import Deque  


class RateLimiter:  # fixed-window limiter
    def __init__(
        self,                  # instance limiter
        per_minute: int,       # gioi han moi phut
    ) -> None:
        """
        Khoi tao bo gioi han theo cua so 60 giay.

        Tra ve:
            None
        """
        self.per_minute = per_minute                       # gioi han mac dinh
        self._buckets: dict[str, Deque[float]] = {}         # key -> timestamps

    def allow(  # check limit
        self,                             # instance limiter
        key: str,                         # khoa theo doi
        limit: int | None = None,         # gioi han ghi de
    ) -> bool:
        """
        Kiem tra xem key co duoc phep truy cap hay khong.

        Tra ve:
            bool: True neu duoc phep, False neu vuot gioi han.
        """
        effective_limit = (                                  # chon gioi han
            limit if limit is not None else self.per_minute
        )
        if effective_limit <= 0:                             # tat gioi han
            return True                                      # luon cho phep
        now = time.monotonic()                               # thoi diem hien tai
        bucket = self._buckets.setdefault(key, deque())      # bucket theo key
        window_start = now - 60                              # cua so 60 giay
        while bucket and bucket[0] < window_start:           # loai bo hit cu
            bucket.popleft()                                 # day hit cu
        if len(bucket) >= effective_limit:                   # vuot gioi han
            return False                                     # tu choi
        bucket.append(now)                                   # ghi nhan hit
        return True                                          # cho phep

    def stats(self) -> dict[str, int]:  # limiter stats
        """
        Lay thong ke nhanh ve so bucket dang su dung.

        Tra ve:
            dict: So luong bucket hien tai.
        """
        return {"buckets": len(self._buckets)}               # thong ke don gian
