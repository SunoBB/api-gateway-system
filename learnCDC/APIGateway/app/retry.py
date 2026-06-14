import asyncio 
from typing import Callable 

import httpx 


async def request_with_retry(  # retry wrapper
    func: Callable[[], "httpx.Response"],  # ham request
    *,                                     # chi cho phep keyword
    max_attempts: int,                     # so lan thu toi da
    backoff_ms: int,                       # thoi gian backoff (ms)
    retry_on_status: set[int],             # ma trang thai can retry
) -> httpx.Response:
    """
    Goi request co retry theo so lan va danh sach status code.

    Tra ve:
        httpx.Response: Response cuoi cung neu thanh cong hoac het lan thu.
    """
    attempt = 0                                              # dem so lan thu
    while True:                                              # vong lap retry
        attempt += 1                                         # tang so lan thu
        try:                                                 # goi request
            response = await func()                          # thuc thi ham
            if response.status_code not in retry_on_status:  # khong can retry
                return response                              # tra ve response
        except httpx.RequestError:                           # loi ket noi
            if attempt >= max_attempts:                      # vuot so lan thu
                raise                                        # nem lai loi
        if attempt >= max_attempts:                          # lan cuoi that bai
            return response                                  # tra ve response
        await asyncio.sleep(backoff_ms / 1000)               # doi backoff
