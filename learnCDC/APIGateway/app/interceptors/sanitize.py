from __future__ import annotations  # forward refs

import json  # json parsing
from typing import Any, Iterable  # typing helpers

HOP_BY_HOP_HEADERS = {  # hop-by-hop headers to drop
    "connection",  # hop-by-hop header
    "keep-alive",  # hop-by-hop header
    "proxy-authenticate",  # hop-by-hop header
    "proxy-authorization",  # hop-by-hop header
    "te",  # hop-by-hop header
    "trailers",  # hop-by-hop header
    "transfer-encoding",  # hop-by-hop header
    "upgrade",  # hop-by-hop header
}  # end set


def _normalize(  # normalize header names
    headers: Iterable[str],  # danh sach header
) -> set[str]:
    """
    Chuan hoa danh sach header ve dang lowercase va bo khoang trang.

    Tra ve:
        set[str]: Tap header da chuan hoa.
    """
    return {h.strip().lower() for h in headers if h.strip()}  # trim va lower


def sanitize_request_headers(  # request header filter
    headers: dict[str, str],         # header request
    extra_drop: Iterable[str],       # header bo sung can bo
) -> dict[str, str]:
    """
    Loai bo hop-by-hop headers va cac header chi dinh them.

    Tra ve:
        dict[str, str]: Header da duoc loc.
    """
    drop = HOP_BY_HOP_HEADERS | _normalize(extra_drop)        # tap header can bo
    return {                                                  # loc header
        k: v for k, v in headers.items() if k.lower() not in drop
    }


def sanitize_response_headers(  # response header filter
    headers: dict[str, str],         # header response
    extra_drop: Iterable[str],       # header bo sung can bo
) -> dict[str, str]:
    """
    Loc header response theo hop-by-hop va danh sach bo sung.

    Tra ve:
        dict[str, str]: Header da duoc loc.
    """
    drop = HOP_BY_HOP_HEADERS | _normalize(extra_drop)        # tap header can bo
    return {                                                  # loc header
        k: v for k, v in headers.items() if k.lower() not in drop
    }


def _mask_value(  # mask JSON fields
    value: Any,                 # gia tri can xu ly
    mask_fields: set[str],      # tap field can mask
) -> Any:
    """
    Mask du lieu theo danh sach field nhay cam.

    Tra ve:
        Any: Gia tri da duoc mask theo cau truc JSON.
    """
    if isinstance(value, dict):                             # xu ly dict
        return {                                            # mask theo key
            k: ("***" if k in mask_fields else _mask_value(v, mask_fields))
            for k, v in value.items()
        }
    if isinstance(value, list):                             # xu ly list
        return [_mask_value(item, mask_fields) for item in value]  # mask item
    return value                                            # gia tri scalar


def sanitize_json_body(  # sanitize JSON body
    body: bytes,                 # body raw
    content_type: str,           # content type header
    mask_fields: Iterable[str],  # danh sach field can mask
) -> bytes:
    """
    Mask cac field nhay cam trong JSON body neu dung content type.

    Tra ve:
        bytes: Body da duoc mask hoac giu nguyen neu khong phai JSON.
    """
    if "application/json" not in content_type.lower():     # chi xu ly JSON
        return body                                        # giu nguyen
    if not body:                                           # body rong
        return body                                        # giu nguyen
    try:                                                   # parse JSON
        payload = json.loads(body)                         # doc JSON
    except json.JSONDecodeError:                           # JSON khong hop le
        return body                                        # giu nguyen
    masked = _mask_value(payload, _normalize(mask_fields)) # mask payload
    return json.dumps(masked, ensure_ascii=True).encode("utf-8")  # encode lai
