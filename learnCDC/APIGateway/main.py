import logging
import time
import uuid
from datetime import datetime
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import Response

from app.bff import load_bff_routes, resolve_bff
from app.cache import TTLCache
from app.circuit_breaker import CircuitBreaker
from app.config import GatewayConfig
from app.dashboard import build_admin_router
from app.iam import verify_request
from app.interceptors.sanitize import (
    sanitize_json_body,
    sanitize_request_headers,
    sanitize_response_headers,
)
from app.ratelimit import RateLimiter
from app.retry import request_with_retry
from app.routes import load_routes, resolve_route
from app.stats import GatewayStats

config = GatewayConfig()

app = FastAPI(title="API Gateway", docs_url="/docs", redoc_url=None)  # app instance

logger = logging.getLogger("api-gateway")  # gateway logger
_log_format = "%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d - %(message)s"  # log format
_handlers: list[logging.Handler] = []  # handler collection
log_dir = Path(config.log_dir)  # log directory path
log_dir.mkdir(parents=True, exist_ok=True)  # ensure log directory exists
_handlers.append(logging.StreamHandler())  # log to stdout
log_file = log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.log"  # daily log file
_handlers.append(logging.FileHandler(log_file, encoding="utf-8"))  # log to file
logging.basicConfig(  # configure logging
    level=config.log_level,  # log level from config
    format=_log_format,  # format string
    datefmt="%Y-%m-%d %H:%M:%S",  # timestamp format
    handlers=_handlers,  # handlers list
)

routes = load_routes(config.routes_path)  # load base routes
bff_routes = load_bff_routes(config.bff_routes_path, config.backend_base_url) if config.bff_enabled else {}  # load BFF routes
rate_limiter = RateLimiter(config.rate_limit_per_minute)  # rate limiter instance
cache = TTLCache(config.cache_max_items, config.cache_ttl_seconds)  # cache instance
cb = CircuitBreaker(config.circuit_breaker_fail_threshold, config.circuit_breaker_timeout_sec)  # circuit breaker
stats = GatewayStats()  # stats collector

app.include_router(build_admin_router(stats, config, cb, cache, rate_limiter))  # admin routes

def get_client_ip(  # resolve client IP
    request: Request,          # doi tuong request
) -> str:
    """
    Lay dia chi IP thuc cua client tu header hoac socket.

    Tra ve:
        str: Dia chi IP client.
    """
    forwarded = request.headers.get("x-forwarded-for", "")  # doc header proxy
    if forwarded:                                           # neu co proxy
        return forwarded.split(",")[0].strip()              # lay IP dau
    return request.client.host if request.client else ""    # fallback socket IP


def is_admin_request(  # check admin path
    path: str,                 # duong dan request
) -> bool:
    """
    Kiem tra request co thuoc nhom admin hay khong.

    Tra ve:
        bool: True neu la duong dan admin.
    """
    return path.startswith("/admin")                       # admin bat dau /admin


def admin_allowed(  # validate admin token
    request: Request,          # doi tuong request
) -> bool:
    """
    Kiem tra request admin co duoc phep truy cap hay khong.

    Tra ve:
        bool: True neu hop le, False neu khong.
    """
    if not config.admin_token:                              # chua cau hinh token
        return True                                         # cho phep admin
    token = request.headers.get("x-admin-token", "")        # lay admin token
    return token == config.admin_token                      # so sanh token


@app.api_route(  # catch-all proxy route
    "/{full_path:path}",  # match all paths
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],  # allowed methods
    include_in_schema=True,  # proxy khỏi OpenAPI bằng include_in_schema=False trong main.py. Warning duplicate operation id sẽ biến mất.
)
async def proxy(full_path: str, request: Request) -> Response:  # main proxy handler
    """
    Xu ly proxy cho moi request vao gateway.

    Thuc hien dinh tuyen, rate limit, auth, circuit breaker, cache va goi upstream.

    Tra ve:
        Response: Response tu upstream hoac tu cache.
    """
    start = time.monotonic()  # start latency timer
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())  # request id for tracing
    method = request.method  # HTTP method
    path = request.url.path  # request path

    if is_admin_request(path) and not admin_allowed(request):  # protect /admin
        return Response(status_code=401, content=b"Unauthorized")  # deny admin

    upstream_base, service_name, route = resolve_route(path, routes, config.backend_base_url)  # base routing
    routed_path = path  # final path used for routing
    bff_name = None  # resolved BFF name
    if config.bff_enabled:  # check if BFF is enabled
        upstream_base, service_name, route, bff_name, routed_path = resolve_bff(  # resolve BFF route
            request,  # incoming request
            path,  # original path
            bff_routes=bff_routes,  # BFF table
            default_upstream=config.backend_base_url,  # fallback upstream
        )

    headers = sanitize_request_headers(dict(request.headers), config.sanitize_request_headers)  # drop hop-by-hop headers
    headers["x-request-id"] = request_id  # propagate request id
    if bff_name:  # include BFF name if present
        headers["x-bff"] = bff_name  # attach BFF header

    client_ip = get_client_ip(request)  # resolve client IP
    user_agent = request.headers.get("user-agent", "")  # read user agent

    rate_limit = route.rate_limit_per_minute if route else None  # per-route rate override
    rate_key = f"{client_ip}:{service_name}:{routed_path}"  # unique rate limit key
    if not rate_limiter.allow(rate_key, rate_limit):  # enforce rate limit
        stats.rate_limited += 1  # increment rate limit counter
        latency_ms = int((time.monotonic() - start) * 1000)  # compute latency
        logger.info(  # log request
            "request_id=%s method=%s path=%s status=%s ip=%s ua=%s latency_ms=%s service=%s",  # log template
            request_id,  # request id
            method,  # method
            path,  # path
            429,  # status code
            client_ip,  # client ip
            user_agent,  # user agent
            latency_ms,  # latency
            service_name,  # service name
        )
        stats.record(429)  # record status
        return Response(status_code=429, content=b"Too Many Requests")  # rate limit response

    if config.require_auth and not path.startswith(config.auth_exempt_paths):  # enforce IAM auth
        authorized = await verify_request(  # run IAM check
            request,  # incoming request
            mode=config.iam_mode,  # auth mode
            header_name=config.iam_header_name,  # auth header name
            static_token=config.iam_static_token,  # static token
            introspect_url=config.iam_introspect_url,  # introspect endpoint
            timeout_sec=config.iam_introspect_timeout_sec,  # introspect timeout
        )
        if not authorized:  # deny if auth fails
            stats.auth_failed += 1  # increment auth failure counter
            latency_ms = int((time.monotonic() - start) * 1000)  # compute latency
            logger.info(  # log request
                "request_id=%s method=%s path=%s status=%s ip=%s ua=%s latency_ms=%s service=%s",  # log template
                request_id,  # request id
                method,  # method
                path,  # path
                401,  # status code
                client_ip,  # client ip
                user_agent,  # user agent
                latency_ms,  # latency
                service_name,  # service name
            )
            stats.record(401)  # record status
            return Response(status_code=401, content=b"Unauthorized")  # auth failed response

    if config.circuit_breaker_enabled and not cb.allow_request(service_name):  # enforce circuit breaker
        stats.circuit_open += 1  # increment circuit-open counter
        latency_ms = int((time.monotonic() - start) * 1000)  # compute latency
        logger.info(  # log request
            "request_id=%s method=%s path=%s status=%s ip=%s ua=%s latency_ms=%s service=%s",  # log template
            request_id,  # request id
            method,  # method
            path,  # path
            503,  # status code
            client_ip,  # client ip
            user_agent,  # user agent
            latency_ms,  # latency
            service_name,  # service name
        )
        stats.record(503)  # record status
        return Response(status_code=503, content=b"Service Unavailable")  # circuit open response

    cache_enabled = bool(route and route.cache_enabled) or config.cache_enabled  # enable cache if route or global
    cache_ttl = route.cache_ttl_seconds if route and route.cache_ttl_seconds else config.cache_ttl_seconds  # route TTL
    cache_key = None  # cache key placeholder
    if cache_enabled and method == "GET":  # cache only GET
        cache_key = f"{service_name}:{routed_path}?{request.url.query}"  # cache key
        cached = cache.get(cache_key)  # try cache
        if cached:  # hit
            stats.cache_hits += 1  # increment cache hit counter
            stats.record(cached.status_code)  # record status
            return Response(  # serve cached response
                content=cached.body,  # cached body
                status_code=cached.status_code,  # cached status
                headers=cached.headers,  # cached headers
            )
        stats.cache_misses += 1  # increment cache miss counter

    upstream_path = routed_path.lstrip("/")  # normalize path
    url = f"{upstream_base.rstrip('/')}/{upstream_path}"  # build upstream URL
    if request.url.query:  # preserve query string
        url = f"{url}?{request.url.query}"  # append query

    body = await request.body()  # read request body
    if config.sanitize_request_body:  # mask sensitive fields
        body = sanitize_json_body(body, request.headers.get("content-type", ""), config.sanitize_json_fields)  # sanitize JSON
        headers.pop("content-length", None)  # remove length for modified body

    async def do_request() -> httpx.Response:  # make upstream request
        """
        Gui request toi upstream va tra ve response.

        Tra ve:
            httpx.Response: Ket qua tu upstream.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:  # tao HTTP client
            return await client.request(  # gui request
                method=method,  # method HTTP
                url=url,  # URL dich
                headers=headers,  # header request
                content=body,  # body request
            )

    try:  # handle upstream calls
        if config.retry_enabled and method in {"GET", "HEAD", "PUT", "DELETE", "OPTIONS"}:  # retry safe methods
            upstream = await request_with_retry(  # run with retry
                do_request,  # request callable
                max_attempts=max(1, config.retry_max_attempts),  # retry attempts
                backoff_ms=config.retry_backoff_ms,  # backoff in ms
                retry_on_status={502, 503, 504},  # retryable status codes
            )
        else:  # no retry
            upstream = await do_request()  # single attempt
        if upstream.status_code >= 500:  # mark server errors
            cb.record_failure(service_name)  # record failure
        else:  # mark success
            cb.record_success(service_name)  # record success
    except httpx.RequestError:  # handle network errors
        cb.record_failure(service_name)  # record failure
        latency_ms = int((time.monotonic() - start) * 1000)  # compute latency
        logger.info(  # log request
            "request_id=%s method=%s path=%s status=%s ip=%s ua=%s latency_ms=%s service=%s",  # log template
            request_id,  # request id
            method,  # method
            path,  # path
            502,  # status code
            client_ip,  # client ip
            user_agent,  # user agent
            latency_ms,  # latency
            service_name,  # service name
        )
        stats.record(502)  # record status
        return Response(status_code=502, content=b"Bad Gateway")  # gateway error

    upstream_headers = dict(upstream.headers)  # upstream headers
    response_headers = sanitize_response_headers(  # drop hop-by-hop headers
        upstream_headers,  # upstream headers
        config.sanitize_response_headers,  # extra drop list
    )
    response_body = upstream.content  # upstream body
    if config.sanitize_response_body:  # mask sensitive fields
        response_body = sanitize_json_body(  # sanitize JSON body
            response_body,  # raw body
            upstream_headers.get("content-type", ""),  # content type
            config.sanitize_json_fields,  # fields to mask
        )
        response_headers.pop("content-length", None)  # remove length for modified body

    cache_control = upstream.headers.get("cache-control", "").lower()  # read cache-control
    if (  # only cache safe responses
        cache_enabled  # cache is enabled
        and method == "GET"  # only GET
        and upstream.status_code == 200  # only success
        and "no-store" not in cache_control  # respect no-store
        and "private" not in cache_control  # respect private
    ):
        cache.set(  # store cache entry
            cache_key,  # cache key
            upstream.status_code,  # status code
            response_headers,  # headers
            response_body,  # body
            ttl_seconds=cache_ttl,  # ttl override
        )

    latency_ms = int((time.monotonic() - start) * 1000)  # compute latency

    logger.info(  # log request
        "request_id=%s method=%s path=%s status=%s ip=%s ua=%s latency_ms=%s service=%s",  # log template
        request_id,  # request id
        method,  # method
        path,  # path
        upstream.status_code,  # status code
        client_ip,  # client ip
        user_agent,  # user agent
        latency_ms,  # latency
        service_name,  # service name
    )

    stats.record(upstream.status_code)  # record status

    return Response(  # return proxied response
        content=response_body,  # response body
        status_code=upstream.status_code,  # response status
        headers=response_headers,  # response headers
    )


if __name__ == "__main__":  # local dev entrypoint
    import uvicorn  # ASGI server

    uvicorn.run(app, host="0.0.0.0", port=8000)  # run app
