import argparse  # CLI arg parser
import asyncio  # async helpers
from typing import Tuple  # typing helper

import httpx  # HTTP client


async def _burst_requests(  # run concurrent requests
    url: str,                  # URL dich
    total: int,                # tong so request
    concurrency: int,          # muc do song song
) -> Tuple[int, int]:
    """
    Gui nhieu request dong thoi de do rate limit va cache.

    Tra ve:
        tuple: (so_luong_200, so_luong_429)
    """
    semaphore = asyncio.Semaphore(concurrency)              # gioi han song song
    status_429 = 0                                          # dem 429
    status_200 = 0                                          # dem 200

    async def _one(  # single request task
        client: httpx.AsyncClient,  # http client
    ) -> None:
        """
        Gui mot request va cap nhat bo dem.

        Tra ve:
            None
        """
        nonlocal status_429, status_200                     # cap nhat bo dem
        async with semaphore:                               # gioi han dong thoi
            resp = await client.get(url)                    # gui request
            if resp.status_code == 429:                     # bi gioi han
                status_429 += 1                             # tang 429
            if resp.status_code == 200:                     # OK
                status_200 += 1                             # tang 200

    async with httpx.AsyncClient(timeout=10.0) as client:   # tao http client
        tasks = [_one(client) for _ in range(total)]        # tao tasks
        await asyncio.gather(*tasks)                        # chay tasks

    return status_200, status_429                           # tra ve bo dem


async def _fetch_json(  # fetch JSON helper
    url: str,  # URL dich
) -> dict:
    """
    Goi endpoint JSON va tra ve payload.

    Tra ve:
        dict: Du lieu JSON da parse.
    """
    async with httpx.AsyncClient(timeout=10.0) as client:   # tao http client
        resp = await client.get(url)                        # gui request
        resp.raise_for_status()                             # raise neu loi
        return resp.json()                                  # tra ve JSON


async def test_rate_limit(  # test rate limiting
    base_url: str,             # base URL
) -> None:
    """
    Chay kiem thu rate limit va in ket qua.

    Tra ve:
        None
    """
    target = f"{base_url}/ping"                             # URL dich
    print(f"[rate_limit] hitting {target}")                 # log dich
    ok, limited = await _burst_requests(                    # gui burst
        target,
        total=80,
        concurrency=20,
    )
    stats = await _fetch_json(f"{base_url}/admin/stats")    # doc stats
    print(                                                  # in ket qua
        {
            "ok": ok,
            "limited": limited,
            "rate_limited": stats.get("rate_limited"),
        }
    )


async def test_cache(  # test cache
    base_url: str,        # base URL
) -> None:
    """
    Chay kiem thu cache va in ket qua.

    Tra ve:
        None
    """
    target = f"{base_url}/ping"                             # URL dich
    print(f"[cache] hitting {target}")                      # log dich
    await _burst_requests(target, total=20, concurrency=5)  # gui burst
    stats = await _fetch_json(f"{base_url}/admin/stats")    # doc stats
    print(                                                  # in ket qua
        {
            "cache_hits": stats.get("cache_hits"),
            "cache_misses": stats.get("cache_misses"),
        }
    )


async def test_circuit(  # test circuit
    base_url: str,           # base URL
) -> None:
    """
    Chay kiem thu circuit breaker va in ket qua.

    Tra ve:
        None
    """
    target = f"{base_url}/ping"                             # URL dich
    print(f"[circuit] hitting {target}")                    # log dich
    await _burst_requests(target, total=20, concurrency=5)  # gui burst
    circuit = await _fetch_json(f"{base_url}/admin/circuit")  # doc circuit
    print(circuit)                                          # in trang thai


def main() -> None:  # CLI entrypoint
    """
    Diem vao chinh cho CLI test gateway.

    Tra ve:
        None
    """
    parser = argparse.ArgumentParser()                     # tao parser
    parser.add_argument(                                   # base URL
        "--base-url",
        default="http://localhost:8000",
    )
    parser.add_argument(                                   # che do test
        "--mode",
        choices=["rate_limit", "cache", "circuit"],
        required=True,
    )
    args = parser.parse_args()                             # parse args

    if args.mode == "rate_limit":                          # test rate limit
        asyncio.run(test_rate_limit(args.base_url))        # chay test
    elif args.mode == "cache":                             # test cache
        asyncio.run(test_cache(args.base_url))             # chay test
    elif args.mode == "circuit":                           # test circuit
        asyncio.run(test_circuit(args.base_url))           # chay test


if __name__ == "__main__":  # script entry
    main()  # run main
