from __future__ import annotations

import json                        
from dataclasses import dataclass  
from typing import Any             

from fastapi import Request        

from .routes import RouteEntry, load_routes, resolve_route


@dataclass(frozen=True)  # config bat bien
class BFFRoutes:  # container routes BFF
    name: str                 # ten BFF
    routes: list[RouteEntry]  # danh sach route
    default_upstream: str     # upstream mac dinh


def load_bff_routes(  # tai cau hinh BFF
    path: str,                         # duong dan file cau hinh
    default_upstream: str,             # upstream mac dinh
) -> dict[str, BFFRoutes]:
    """
    Tai cau hinh BFF tu file JSON va chuan hoa ve cau truc noi bo.

    Xay dung ban do BFF tu cau hinh, cho phep dung routes inline hoac
    routes tham chieu bang file ngoai.

    Tra ve:
        dict: Ban do BFF theo ten va danh sach route da chuan hoa.
    """
    with open(path, "r", encoding="utf-8") as fh:             # mo file cau hinh
        raw: dict[str, Any] = json.load(fh)                   # doc JSON

    bff_map: dict[str, BFFRoutes] = {}                         # map ket qua
    for name, payload in raw.get("bffs", {}).items():          # duyet danh sach BFF
        routes_path = payload.get("routes_path")               # file routes rieng
        if routes_path:                                        # uu tien file routes
            routes = load_routes(routes_path)                  # tai routes tu file
        else:                                                  # dung routes inline
            routes = []                                        # khoi tao danh sach
            for item in payload.get("routes", []):             # duyet routes
                routes.append(                                 # them route
                    RouteEntry(                                # tao RouteEntry
                        prefix=item["prefix"],                 # prefix route
                        service=item.get(                      # ten service
                            "service",
                            item["prefix"],
                        ),
                        upstream=item["upstream"],             # upstream URL
                        rate_limit_per_minute=item.get(        # gioi han
                            "rate_limit_per_minute"
                        ),
                        cache_enabled=item.get(                # bat cache
                            "cache_enabled"
                        ),
                        cache_ttl_seconds=item.get(            # TTL cache
                            "cache_ttl_seconds"
                        ),
                    )
                )
        bff_map[name] = BFFRoutes(                             # dang ky BFF
            name=name,                                         # ten BFF
            routes=routes,                                     # danh sach routes
            default_upstream=payload.get(                      # upstream mac dinh
                "default_upstream",
                default_upstream,
            ),
        )
    return bff_map                                             # tra ve map


def resolve_bff(  # resolve BFF routing
    request: Request,                  # doi tuong HTTP request dau vao
    path: str,                         # duong dan URL duoc yeu cau
    *,                                 # chi cho phep keyword
    bff_routes: dict[str, BFFRoutes],  # ban do dinh tuyen BFF
    default_upstream: str,             # service du phong khi khong tim thay route
) -> tuple[str, str, RouteEntry | None, str | None, str]:  # tuple ket qua routing
    """
    Xu ly dinh tuyen BFF (Backend For Frontend) cho request dau vao.

    Xac dinh upstream service va route phu hop dua tren BFF header va quy tac
    dinh tuyen da cau hinh. Su dung default upstream neu khong tim thay ket qua khop.

    Tra ve:
        tuple: (upstream, service, route_entry, bff_name, routed_path)
    """
    bff_name = request.headers.get("x-bff")                    # lay ten BFF tu header
    routed_path = path                                         # path sau khi strip BFF

    if path.startswith("/bff/"):                               # kiem tra BFF theo path
        parts = path.split("/", 3)                             # tach path
        if len(parts) >= 3:                                    # bao dam co ten BFF
            bff_name = parts[2]                                # lay ten BFF
            routed_path = "/" + parts[3] if len(parts) == 4 else "/"  # bo prefix BFF

    if not bff_name:                                           # khong chi dinh BFF
        return default_upstream, "backend-service", None, None, routed_path  # fallback

    bff = bff_routes.get(bff_name)                             # tim BFF
    if not bff:                                                # BFF khong ton tai
        return default_upstream, "backend-service", None, bff_name, routed_path  # fallback

    upstream, service, route = resolve_route(                  # resolve route
        routed_path,
        bff.routes,
        bff.default_upstream,
    )
    return upstream, service, route, bff_name, routed_path      # ket qua cuoi
