import os  
from dataclasses import dataclass  


@dataclass(frozen=True)  # immutable config container
class GatewayConfig:  # gateway configuration
    backend_base_url: str = os.getenv("BACKEND_BASE_URL", "http://localhost:8001")  # default upstream
    routes_path: str = os.getenv("GATEWAY_ROUTES_PATH", "routes.json")  # routes file path
    log_level: str = os.getenv("GATEWAY_LOG_LEVEL", "INFO")  # logging level
    log_dir: str = os.getenv("GATEWAY_LOG_DIR", "logs")  # log directory

    require_auth: bool = os.getenv("GATEWAY_REQUIRE_AUTH", "false").lower() == "true"  # global auth toggle
    auth_exempt_paths: tuple[str, ...] = tuple(  # auth bypass list
        p.strip()  # trim spaces
        for p in os.getenv("GATEWAY_AUTH_EXEMPT_PATHS", "/ping,/health,/docs,/openapi.json").split(",")  # read list
        if p.strip()  # skip empties
    )

    rate_limit_per_minute: int = int(os.getenv("GATEWAY_RATE_LIMIT_PER_MINUTE", "120"))  # default limit

    cache_enabled: bool = os.getenv("GATEWAY_CACHE_ENABLED", "false").lower() == "true"  # cache toggle
    cache_ttl_seconds: int = int(os.getenv("GATEWAY_CACHE_TTL_SECONDS", "30"))  # cache ttl
    cache_max_items: int = int(os.getenv("GATEWAY_CACHE_MAX_ITEMS", "512"))  # cache size

    retry_enabled: bool = os.getenv("GATEWAY_RETRY_ENABLED", "true").lower() == "true"  # retry toggle
    retry_max_attempts: int = int(os.getenv("GATEWAY_RETRY_MAX_ATTEMPTS", "2"))  # max retry attempts
    retry_backoff_ms: int = int(os.getenv("GATEWAY_RETRY_BACKOFF_MS", "200"))  # backoff in ms

    circuit_breaker_enabled: bool = os.getenv("GATEWAY_CB_ENABLED", "true").lower() == "true"  # CB toggle
    circuit_breaker_fail_threshold: int = int(os.getenv("GATEWAY_CB_FAIL_THRESHOLD", "5"))  # failure threshold
    circuit_breaker_timeout_sec: int = int(os.getenv("GATEWAY_CB_TIMEOUT_SEC", "30"))  # open timeout

    iam_mode: str = os.getenv("GATEWAY_IAM_MODE", "none")  # IAM mode
    iam_header_name: str = os.getenv("GATEWAY_IAM_HEADER", "authorization")  # auth header name
    iam_static_token: str = os.getenv("GATEWAY_IAM_STATIC_TOKEN", "")  # static token
    iam_introspect_url: str = os.getenv("GATEWAY_IAM_INTROSPECT_URL", "")  # introspect endpoint
    iam_introspect_timeout_sec: int = int(os.getenv("GATEWAY_IAM_INTROSPECT_TIMEOUT_SEC", "3"))  # IAM timeout

    admin_token: str = os.getenv("GATEWAY_ADMIN_TOKEN", "")  # admin token

    bff_enabled: bool = os.getenv("GATEWAY_BFF_ENABLED", "false").lower() == "true"  # BFF toggle
    bff_routes_path: str = os.getenv("GATEWAY_BFF_ROUTES_PATH", "bff_routes.json")  # BFF route file

    sanitize_request_headers: tuple[str, ...] = tuple(  # extra request header drops
        h.strip()  # trim spaces
        for h in os.getenv("GATEWAY_SANITIZE_REQUEST_HEADERS", "").split(",")  # read list
        if h.strip()  # skip empties
    )
    sanitize_response_headers: tuple[str, ...] = tuple(  # extra response header drops
        h.strip()  # trim spaces
        for h in os.getenv("GATEWAY_SANITIZE_RESPONSE_HEADERS", "").split(",")  # read list
        if h.strip()  # skip empties
    )

    sanitize_json_fields: tuple[str, ...] = tuple(  # fields to mask in JSON
        h.strip()  # trim spaces
        for h in os.getenv("GATEWAY_SANITIZE_JSON_FIELDS", "password,token,api_key,secret").split(",")  # read list
        if h.strip()  # skip empties
    )
    sanitize_request_body: bool = os.getenv("GATEWAY_SANITIZE_REQUEST_BODY", "false").lower() == "true"  # mask req body
    sanitize_response_body: bool = os.getenv("GATEWAY_SANITIZE_RESPONSE_BODY", "false").lower() == "true"  # mask resp body
