from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse

from .stats import GatewayStats  # stats model
from .routes import load_routes  # load routes for admin


def build_admin_router(  # admin router builder
    stats: GatewayStats,   # doi tuong thong ke
    config,                # cau hinh gateway
    circuit_breaker,       # circuit breaker
    cache,                 # cache
    rate_limiter,          # rate limiter
):
    """
    Tao router quan tri cho cac endpoint theo doi he thong.

    Tra ve:
        APIRouter: Router da duoc dang ky cac endpoint admin.
    """
    router = APIRouter(prefix="/admin", tags=["admin"])        # tao router

    @router.get("/health")  # health endpoint
    async def health():  # handler
        """
        Endpoint kiem tra suc khoe he thong.

        Tra ve:
            dict: Trang thai he thong.
        """
        return {"status": "ok"}                                # payload don gian

    @router.get("/stats")  # stats endpoint
    async def stats_endpoint():  # handler
        """
        Endpoint thong ke tong quan gateway.

        Tra ve:
            JSONResponse: Du lieu thong ke da tong hop.
        """
        return JSONResponse(                                   # tra ve JSON
            {
                "requests": stats.total_requests,              # tong request
                "errors": stats.total_errors,                  # tong error
                "rate_limited": stats.rate_limited,            # so lan bi chan
                "auth_failed": stats.auth_failed,              # so lan auth fail
                "cache_hits": stats.cache_hits,                # so lan cache hit
                "cache_misses": stats.cache_misses,            # so lan cache miss
                "circuit_open": stats.circuit_open,            # so lan circuit open
                "status_counts": stats.by_status,              # histogram status
            }
        )

    @router.get("/routes")  # routes endpoint
    async def routes_endpoint():  # handler
        """
        Endpoint tra ve danh sach routes.

        Tra ve:
            JSONResponse: Danh sach route dang ap dung.
        """
        return JSONResponse(                                   # expose routes
            {"routes": [r.__dict__ for r in load_routes(config.routes_path)]}
        )

    @router.get("/circuit")  # circuit endpoint
    async def circuit_endpoint():  # handler
        """
        Endpoint tra ve trang thai circuit breaker.

        Tra ve:
            JSONResponse: Snapshot circuit breaker hien tai.
        """
        return JSONResponse(circuit_breaker.snapshot())        # trang thai circuit

    @router.get("/dashboard", response_class=HTMLResponse)  # HTML dashboard
    async def dashboard(request: Request):  # handler
        """
        Endpoint tra ve dashboard HTML.

        Tra ve:
            HTMLResponse: Trang HTML thong ke.
        """
        stats_payload = {                                     # payload the thong ke
            "requests": stats.total_requests,                 # tong request
            "errors": stats.total_errors,                     # tong error
            "rate_limited": stats.rate_limited,               # bi chan
            "auth_failed": stats.auth_failed,                 # auth fail
            "cache_hits": stats.cache_hits,                   # cache hit
            "cache_misses": stats.cache_misses,               # cache miss
            "circuit_open": stats.circuit_open,               # circuit open
        }
        return HTMLResponse(                                  # tra ve HTML
            """                                               # template HTML
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>API Gateway Dashboard</title>
  <style>
    body { font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; padding: 24px; }
    h1 { margin-bottom: 12px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
    .card { background: #111827; border: 1px solid #1f2937; padding: 16px; border-radius: 8px; }
    .muted { color: #94a3b8; font-size: 12px; }
  </style>
</head>
<body>
  <h1>API Gateway Dashboard</h1>
  <div class="grid">
    %s
  </div>
</body>
</html>
"""                                                     # ket thuc template
            % "\n".join(                                  # format card
                f"<div class='card'><div class='muted'>{key}</div><div>{value}</div></div>"
                for key, value in stats_payload.items()   # duyet thong ke
            )
        )

    return router                                           # tra ve router
