import json 
from dataclasses import dataclass 
from typing import Any 


@dataclass(frozen=True)  # Immutable - không thể sửa sau khi tạo
class RouteEntry:
    prefix: str                        # Đường dẫn bắt đầu (*Eg: /api/v1/users)
    service: str                       # Tên service (để log/monitor)
    upstream: str                      # URL backend thực tế
    rate_limit_per_minute: int | None  # Giới hạn request/phút (optional)
    cache_enabled: bool | None         # Có cache không? (optional)
    cache_ttl_seconds: int | None      # Cache bao lâu? (optional)


def load_routes(  # load routes from JSON
    path: str,                         # duong dan file routes
) -> list[RouteEntry]:
    """
    Doc danh sach route tu file JSON va chuan hoa ve RouteEntry.

    Tra ve:
        list[RouteEntry]: Danh sach route da duoc parse.
    """
    with open(path, "r", encoding="utf-8") as fh:             # mo file
        raw: dict[str, Any] = json.load(fh)                   # doc JSON

    routes: list[RouteEntry] = []                             # khoi tao danh sach
    for item in raw.get("routes", []):                        # duyet route entries
        routes.append(                                        # them route
            RouteEntry(                                       # tao RouteEntry
                prefix=item["prefix"],                        # prefix route
                service=item.get(                             # ten service
                    "service",
                    item["prefix"],
                ),
                upstream=item["upstream"],                    # upstream URL
                rate_limit_per_minute=item.get(               # gioi han
                    "rate_limit_per_minute"
                ),
                cache_enabled=item.get(                       # bat cache
                    "cache_enabled"
                ),
                cache_ttl_seconds=item.get(                   # TTL cache
                    "cache_ttl_seconds"
                ),
            )
        )
    return routes                                             # tra ve danh sach


def resolve_route(  # match route
    path: str,                         # duong dan request
    routes: list[RouteEntry],          # danh sach route
    default_upstream: str,             # upstream mac dinh
) -> tuple[str, str, RouteEntry | None]:
    """
    Tim route phu hop theo prefix va tra ve thong tin dinh tuyen.

    Tra ve:
        tuple: (upstream, service, route_entry) neu tim thay, hoac fallback.
    """
    for route in routes:                                   # duyet routes
        if path.startswith(route.prefix):                  # match prefix
            return route.upstream, route.service, route     # tra ve match
    return default_upstream, "backend-service", None        # fallback
