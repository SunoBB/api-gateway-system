import json
import os
import time
import urllib.request
from typing import Any, Dict, Optional

from jose import jwt


_JWKS_CACHE: Dict[str, Any] = {"data": None, "fetched_at": 0}


def _load_json(url: str) -> Dict[str, Any]:
    with urllib.request.urlopen(url, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_jwks() -> Dict[str, Any]:
    issuer = os.getenv("KEYCLOAK_ISSUER", "").rstrip("/")
    jwks_url = os.getenv("KEYCLOAK_JWKS_URL") or f"{issuer}/protocol/openid-connect/certs"
    cache_ttl = int(os.getenv("KEYCLOAK_JWKS_CACHE_TTL_SEC", "300"))
    now = int(time.time())

    cached = _JWKS_CACHE.get("data")
    fetched_at = int(_JWKS_CACHE.get("fetched_at") or 0)
    if cached and now - fetched_at < cache_ttl:
        return cached

    jwks = _load_json(jwks_url)
    _JWKS_CACHE["data"] = jwks
    _JWKS_CACHE["fetched_at"] = now
    return jwks


def verify_keycloak_token(token: str) -> Dict[str, Any]:
    issuer = os.getenv("KEYCLOAK_ISSUER", "").rstrip("/")
    audience = os.getenv("KEYCLOAK_AUDIENCE", "")
    if not issuer:
        raise ValueError("KEYCLOAK_ISSUER is required")

    header = jwt.get_unverified_header(token)
    jwks = _get_jwks()
    key = next((k for k in jwks.get("keys", []) if k.get("kid") == header.get("kid")), None)
    if not key:
        raise ValueError("JWKS key not found for token kid")

    options = {"verify_aud": bool(audience)}
    payload = jwt.decode(
        token,
        key,
        algorithms=[header.get("alg", "RS256")],
        audience=audience or None,
        issuer=issuer,
        options=options,
    )
    return payload
