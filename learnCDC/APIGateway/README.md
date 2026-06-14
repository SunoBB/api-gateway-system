# API Gateway

Gateway cung cấp các chức năng: routing, rate limit, cache, retry, circuit breaker, IAM auth,
OpenAPI docs và admin dashboard.

Cấu hình route:
- `routes.json` cho routing nội bộ
- `bff_routes.json` cho BFF (tùy chọn)

## Chạy nhanh

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Cài đặt nhanh (local)

1) Cài Python và pip
- Khuyến nghị Python 3.10+.

2) Tạo file env (tùy chọn)
- Tạo file `.env` trong `APIGateway/` nếu muốn đổi cấu hình mặc định.
- Ví dụ:
```bash
GATEWAY_REQUIRE_AUTH=true
GATEWAY_IAM_MODE=introspect
GATEWAY_IAM_INTROSPECT_URL=http://localhost:8001/api/v1/auth/introspect
GATEWAY_RATE_LIMIT_PER_MINUTE=120
GATEWAY_CACHE_ENABLED=true
GATEWAY_CACHE_TTL_SECONDS=30
```

3) Run gateway
```bash
cd APIGateway
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

4) Kiểm tra
- `GET /admin/health`
- `GET /docs`

## Docker

```bash
docker compose up --build
```

## Cấu hình

Biến môi trường:

- `BACKEND_BASE_URL` (mặc định `http://localhost:8001`)
- `GATEWAY_ROUTES_PATH` (mặc định `routes.json`)
- `GATEWAY_LOG_LEVEL` (mặc định `INFO`)
- `GATEWAY_LOG_DIR` (mặc định `logs`)

- `GATEWAY_BFF_ENABLED` (mặc định `false`)
- `GATEWAY_BFF_ROUTES_PATH` (mặc định `bff_routes.json`)

- `GATEWAY_REQUIRE_AUTH` (mặc định `false`)
- `GATEWAY_AUTH_EXEMPT_PATHS` (mặc định `/ping,/health,/docs,/openapi.json`)
- `GATEWAY_IAM_MODE` (mặc định `none`, options: `none|static|introspect`)
- `GATEWAY_IAM_HEADER` (mặc định `authorization`)
- `GATEWAY_IAM_STATIC_TOKEN` (bắt buộc khi `GATEWAY_IAM_MODE=static`)
- `GATEWAY_IAM_INTROSPECT_URL` (bắt buộc khi `GATEWAY_IAM_MODE=introspect`)
- `GATEWAY_IAM_INTROSPECT_TIMEOUT_SEC` (mặc định `3`)

- `GATEWAY_RATE_LIMIT_PER_MINUTE` (mặc định `120`)

- `GATEWAY_CACHE_ENABLED` (mặc định `false`)
- `GATEWAY_CACHE_TTL_SECONDS` (mặc định `30`)
- `GATEWAY_CACHE_MAX_ITEMS` (mặc định `512`)

- `GATEWAY_RETRY_ENABLED` (mặc định `true`)
- `GATEWAY_RETRY_MAX_ATTEMPTS` (mặc định `2`)
- `GATEWAY_RETRY_BACKOFF_MS` (mặc định `200`)

- `GATEWAY_CB_ENABLED` (mặc định `true`)
- `GATEWAY_CB_FAIL_THRESHOLD` (mặc định `5`)
- `GATEWAY_CB_TIMEOUT_SEC` (mặc định `30`)

- `GATEWAY_SANITIZE_REQUEST_HEADERS` (danh sách header bỏ trước khi gọi upstream)
- `GATEWAY_SANITIZE_RESPONSE_HEADERS` (danh sách header bỏ trước khi trả về)
- `GATEWAY_SANITIZE_JSON_FIELDS` (danh sách key JSON cần mask)
- `GATEWAY_SANITIZE_REQUEST_BODY` (mặc định `false`)
- `GATEWAY_SANITIZE_RESPONSE_BODY` (mặc định `false`)

- `GATEWAY_ADMIN_TOKEN` (tùy chọn, header `X-Admin-Token`)

## Admin

- `GET /admin/health`
- `GET /admin/stats`
- `GET /admin/routes`
- `GET /admin/circuit`
- `GET /admin/dashboard`

## OpenAPI

- `GET /docs`
- `GET /openapi.json`

## BFF

- Dùng header `X-BFF: web` hoặc path `/bff/web/...` để route theo BFF routes.

## Logging

Gateway chỉ log metadata (không log body/token):

- thời gian request, method, path, status code
- client IP, user-agent
- latency
- tên service đích
- request ID (truyền qua `X-Request-ID`)

Mục này mô tả từng phần để dễ đọc code nhanh:

- `main.py`: Entry point FastAPI. Xử lý proxy, log, retry, cache, ratelimit, circuit breaker, IAM, và admin router.
- `app/config.py`: Đọc ENV và gom cấu hình gateway.
- `app/routes.py`: Đọc `routes.json` và resolve route theo prefix.
- `app/bff.py`: Đọc `bff_routes.json` và resolve BFF theo header/path.
- `app/ratelimit.py`: Rate limiter cửa sổ 60 giây theo key.
- `app/cache.py`: TTL cache in-memory + LRU.
- `app/retry.py`: Wrapper retry cho request an toàn.
- `app/circuit_breaker.py`: Circuit breaker theo service.
- `app/stats.py`: Bộ đếm thống kê cho admin.
- `app/iam.py`: Xác thực IAM (none/static/introspect).
- `app/interceptors/sanitize.py`: Lọc header hop-by-hop và mask JSON. (Config theo dạng *** nếu truyền tham số nhạy cảm).
- `app/dashboard.py`: Admin router và trang HTML dashboard.
- `tools/test_gateway.py`: Script test rate limit/cache/circuit.

## Flow Request (GW)

Luồng thực thi khi có request vào GW:

1. Nạp config từ ENV và khởi tạo các thành phần (routes, BFF, rate limiter, cache, circuit breaker, stats).
2. Nhận request trong `proxy` (catch-all route).
3. Nếu là `/admin/*` thì kiểm tra `X-Admin-Token` (nếu cấu hình).
4. Resolve route cơ bản theo `routes.json`.
5. Nếu BFF bật, resolve BFF theo `X-BFF` hoặc đường dẫn `/bff/<name>/...`.
6. Sanitize header request (bỏ hop-by-hop + header cần bỏ).
7. Rate limit theo key `ip:service:routed_path`, nếu vượt thì trả 429.
8. Nếu `GATEWAY_REQUIRE_AUTH` bật, chạy IAM (none/static/introspect), nếu fail trả 401.
9. Nếu circuit breaker mở, trả 503.
10. Nếu cache bật và GET: check cache, hit thì trả response ngay.
11. Tạo URL upstream + query, đọc body (mask JSON nếu bật).
12. Gọi upstream (có retry cho method an toàn nếu bật).
13. Cập nhật circuit breaker theo kết quả (success/failure).
14. Sanitize response headers/body nếu bật.
15. Nếu đủ điều kiện, lưu cache.
16. Log thông tin + cập nhật stats, trả response về client.
