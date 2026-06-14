# Báo cáo triển khai API Gateway & CDC

## 1) Tổng quan kiến trúc

Hệ thống được tách thành 2 service chính:
- **API Gateway**: cửa ngõ duy nhất vào backend,负责 định tuyến, bảo vệ và quan sát traffic.
- **Backend**: xử lý nghiệp vụ auth/users và CDC LISTEN/NOTIFY.

Luồng tổng thể:
1) Client gọi Gateway.
2) Gateway kiểm tra rate limit → IAM auth → circuit breaker → cache (GET).
3) Gateway forward request đến backend theo route/BFF.
4) Backend xử lý nghiệp vụ + ghi dữ liệu vào DB.
5) Trigger CDC ghi event vào `cdc_events` và `NOTIFY` qua `db_changes`.
6) Listener trong backend nhận event và gọi handler.

## 2) Thành phần triển khai

### 2.1 API Gateway
Đã triển khai các chức năng:
- **Routing** theo `routes.json` (nội bộ) và `bff_routes.json` (BFF).
- **Rate limit** theo IP + route.
- **Cache** cho GET (TTL).
- **Retry** cho method idempotent.
- **Circuit breaker** theo service.
- **IAM auth** (none/static/introspect).
- **OpenAPI** (`/docs`) và **Admin dashboard** (`/admin/*`).
- **Logging** tối giản (metadata, không log body/token/PII).

File chính:
- `APIGateway/main.py`
- `APIGateway/app/*`
- `APIGateway/routes.json`
- `APIGateway/bff_routes.json`

### 2.2 Backend
Đã triển khai các chức năng:
- **Auth API** + **Users API**.
- **CDC LISTEN/NOTIFY** với `PostgresListener`.
- **Schema** chia module: `user.sql`, `auth.sql`.

File chính:
- `be/main.py`
- `be/app/modules/auth/*`
- `be/app/modules/users/*`
- `db/schemas/master.sql`
- `db/schemas/cdc_pgr.sql`

### 2.3 Database
- PostgreSQL 1 instance (Docker).
- Trigger CDC ghi `cdc_events` và `NOTIFY` channel `db_changes`.

## 3) Cách triển khai (Setup)

### 3.1 DB
Chạy PostgreSQL:
```bash
docker compose up -d
```

Apply schema + trigger:
```bash
psql -d dreamchaserhub -U dreamchaserhub -f db/schemas/master.sql
psql -d dreamchaserhub -U dreamchaserhub -f db/schemas/cdc_pgr.sql
```

### 3.2 Backend
```bash
cd be
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

### 3.3 API Gateway
```bash
cd APIGateway
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Route mặc định:
```json
{
  "routes": [
    { "prefix": "/api/v1", "service": "backend-service", "upstream": "http://localhost:8001" }
  ]
}
```

## 4) Chi tiết vận hành

### 4.1 Routing & BFF
- Route nội bộ theo `routes.json`.
- BFF theo `bff_routes.json`, chọn bằng `X-BFF` hoặc `/bff/{name}/...`.

### 4.2 IAM
Mode:
- `none`: không kiểm tra.
- `static`: so sánh token với `GATEWAY_IAM_STATIC_TOKEN`.
- `introspect`: POST tới `GATEWAY_IAM_INTROSPECT_URL`.

### 4.3 Rate limit
Giới hạn request theo IP + route. Nếu vượt:
`429 Too Many Requests`.

### 4.4 Cache
Cache GET có TTL. Cache hợp lệ khi:
- status 200
- không có `cache-control: no-store/private`.

### 4.5 Circuit breaker
Ngắt request khi backend lỗi liên tục:
- **Closed** → hoạt động bình thường
- **Open** → chặn request
- **Half-open** → thử lại

### 4.6 Logging
Gateway chỉ log metadata:
- thời gian, method, path, status, IP, user-agent, latency, service, request_id.
- **Không** log body/token/PII.

Backend log nghiệp vụ (tối giản, không log PII).

## 5) Kết quả kiểm thử (demo)

### 5.1 Rate limit
Thực hiện nhiều request trong thời gian ngắn:
- `/admin/stats` tăng `rate_limited`
- log gateway ghi `429 Too Many Requests`

### 5.2 Circuit breaker
Khi backend lỗi liên tục:
- `/admin/circuit` chuyển trạng thái `opened_at` cho service
- gateway trả `503 Service Unavailable`

### 5.3 Cache
Khi bật cache GET:
- `/admin/stats` tăng `cache_hits`
- latency giảm rõ rệt ở request lặp lại

## 6) Ghi chú

- Gateway chỉ làm điều phối, không xử lý nghiệp vụ.
- CDC LISTEN/NOTIFY phù hợp realtime nhẹ, không đảm bảo 100% delivery.

## B) SETUP API GATEWAY

### B.1 Luồng request (đúng trọng tâm)
1) Client gửi request đến Gateway.
2) Gateway chạy chuỗi middleware: rate limit → IAM → circuit breaker → cache (GET).
3) Gateway resolve route (routes/BFF) và forward request sang backend.
4) Backend xử lý nghiệp vụ, truy DB và trả response.
5) Gateway nhận response, ghi log metadata, trả lại cho client.
6) Với lỗi backend hoặc timeout: gateway áp dụng retry/circuit và trả lỗi chuẩn hóa.

Luồng BFF (ASCII):
```
Client           Gateway (BFF)              Backend
  |   Request        |                         |
  |----------------->|                         |  (1) Client → Gateway
  |                  | Forward req             |
  |                  |------------------------>|  (2) Gateway → Backend
  |                  |         Response        |
  |                  |<------------------------|  (3) Backend → Gateway
  |   Response       |                         |
  |<-----------------|                         |  (4) Gateway → Client
```

### B.2 Kiến thức/khái niệm đã dùng
- **Routing/BFF**: tách route nội bộ và route theo BFF để tối ưu API theo từng client.
- **Rate limit**: bảo vệ tài nguyên theo IP + route.
- **IAM auth**: chuẩn hóa lớp xác thực trước khi vào backend.
- **Retry + Circuit breaker**: tăng độ ổn định khi backend chập chờn.
- **Cache GET**: giảm tải backend và giảm latency.
- **OpenAPI & Admin**: quan sát và vận hành gateway.
- **Log an toàn**: chỉ metadata, không log token/PII.
- **Timeout**: giới hạn thời gian upstream để tránh treo request.
- **Idempotency**: chỉ retry với method an toàn (GET/PUT) hoặc theo policy.
- **Header forwarding**: truyền `X-Request-Id` để truy vết.

### B.3 Các phần cần cải tiến
- **Config**: gom cấu hình vào env + validate cấu hình khi khởi động.
- **Metrics**: xuất Prometheus metrics thay vì chỉ dashboard nội bộ.
- **Tracing**: bổ sung trace id xuyên suốt gateway → backend.
- **Policy**: tách rule rate limit/iam/circuit theo route rõ ràng hơn.
- **Error handling**: chuẩn hóa error response để client xử lý thống nhất.
- **Healthcheck**: thêm upstream healthcheck chủ động để circuit mở sớm.
- **Security**: bổ sung allowlist/denylist theo IP + kiểm soát CORS.
- **Cache control**: cho phép cấu hình TTL per-route và header override.

### B.4 Hướng đi
- Chuẩn hóa hợp đồng API theo OpenAPI + versioning rõ ràng.
- Tách module gateway thành các package nhỏ (routing, auth, resilience).
- Chuẩn bị cho scale ngang bằng Redis cache/rate limit shared.
- Bổ sung worker async cho logging/metrics để giảm latency.
- Xây dựng policy-as-code để cấu hình gateway qua file/DB.

### B.5 Work follow (đề xuất)
- Viết test e2e cho luồng rate limit, circuit breaker, cache.
- Bổ sung CI chạy lint + test.
- Bổ sung dashboard quan sát (Prometheus + Grafana).
- Viết tài liệu API gateway setup + checklist vận hành.
- Benchmark latency trước/sau cache để đo hiệu quả.

### B.6 Code minh họa (rút gọn)

Middleware pipeline (ý tưởng luồng xử lý):
```python
# APIGateway/main.py (minh họa)
app = FastAPI()
app.middleware("http")(rate_limit)
app.middleware("http")(iam_auth)
app.middleware("http")(circuit_breaker)
app.middleware("http")(cache_get)
app.middleware("http")(forward_to_upstream)
```

Route cấu hình tối thiểu:
```json
{
  "routes": [
    { "prefix": "/api/v1", "service": "backend-service", "upstream": "http://localhost:8001" }
  ]
}
```

IAM static token:
```env
GATEWAY_IAM_MODE=static
GATEWAY_IAM_STATIC_TOKEN=your-token
```

IAM introspect:
```env
GATEWAY_IAM_MODE=introspect
GATEWAY_IAM_INTROSPECT_URL=http://localhost:8001/api/v1/auth/introspect
```

Rate limit per route (ví dụ policy):
```json
{
  "limits": [
    { "route": "/api/v1/auth", "requests": 10, "window_seconds": 60 }
  ]
}
```

Cache GET:
```python
# APIGateway/app/cache.py (minh họa)
if request.method == "GET" and response.status_code == 200:
    cache.set(key, response, ttl=cache_ttl)
```

Circuit breaker:
```python
# APIGateway/app/circuit.py (minh họa)
if breaker.is_open(service):
    return JSONResponse(status_code=503, content={"message": "Service Unavailable"})
```

## C) LUỒNG BACKEND (FULL)

### C.1 Luồng xử lý request (đúng theo code)
1) Backend nhận request từ Gateway vào FastAPI app (`be/main.py`).
2) CORS + LogMiddleware chạy trước khi vào router.
3) Router `/api/v1` định tuyến vào module `auth` hoặc `users`.
4) Dependency khởi tạo:
   - `get_postgres()` lấy asyncpg pool.
   - `AuthGuard()` kiểm tra `Authorization: Bearer <token>` cho route cần auth.
5) Service chạy validate input bằng validators, gọi repository thao tác DB.
6) Service trả response chuẩn hóa bằng `success_response/error_response`.
7) Nếu ghi DB: trigger CDC ghi `cdc_events` và `NOTIFY` (đã setup ở DB).

### C.2 Luồng Auth + JWT + Token store (theo code)
1) Register/Login tạo **access_token** + **refresh_token** bằng `jose.jwt` (HS256).
2) Token payload gồm `sub`, `user_id`, `user_name`, `role`, `exp`, `iat`.
3) Token được lưu trong DB qua `store_user_tokens` (không dùng Redis).
4) AuthGuard verify JWT chữ ký, sau đó check token tồn tại trong DB.
5) Refresh token: verify token ở DB → tạo token mới → update DB.
6) Logout: xóa token trong DB.
7) Reset/Forgot password: OTP lưu DB, email gửi qua `core.mail`.

### C.3 Luồng CDC LISTEN/NOTIFY (theo code)
1) Startup `lifespan` khởi tạo Postgres pool.
2) Nếu `POSTGRES_LISTEN_ENABLED`: tạo `PostgresListener` và register handler cho bảng `users`.
3) `keep_alive()` chạy song song để duy trì kết nối.
4) DB `NOTIFY` channel `db_changes` → listener nhận event → handler xử lý.

### C.4 Kiến thức/khái niệm đã dùng (từ code)
- **FastAPI**: router, dependency injection, middleware.
- **CORS**: whitelist localhost ports trong `main.py`.
- **AuthGuard**: verify JWT + kiểm tra token trong DB + role hierarchy.
- **JWT (HS256)**: access/refresh token có `exp/iat`.
- **asyncpg pool**: thao tác DB bất đồng bộ.
- **DTO response**: `SuccessResponse`, `ErrorResponse`, `PaginatedResponse`.
- **CDC LISTEN/NOTIFY**: listener + handler theo bảng `users`.

### C.5 Các phần cần cải tiến
- **Key management**: tách secret theo môi trường, hỗ trợ key rotation.
- **JWT refresh rotation**: xoay refresh token nếu cần tăng bảo mật.
- **Retry listener**: tự reconnect khi listener lỗi/đứt.
- **Idempotent handler**: tránh xử lý trùng event.
- **Observability**: metrics/trace cho request và listener.

### C.6 Hướng đi
- Chuẩn hóa schema CDC (type/version/source).
- Tách listener ra worker/service riêng nếu tải tăng.
- Thêm queue (Redis/Kafka) nếu cần delivery đảm bảo.

### C.7 Work follow (đề xuất)
- Viết test integration cho Auth/Users + CDC trigger/notify.
- Giả lập lỗi DB để kiểm tra reconnect listener.
- Benchmark độ trễ CDC end-to-end.

### C.8 Code minh họa (rút gọn, đúng theo code)

JWT tạo token:
```python
# be/app/core/security.py
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    to_encode["type"] = "access"
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
```

AuthGuard verify + check token DB:
```python
# be/app/deps/auth.py
email, user_id, user_name, role = verify_token(token, "access")
repository = AccountRepository(pool)
token_valid = await repository.is_token_valid(user_id, token)
```

Register/Login lưu token DB:
```python
# be/app/modules/auth/services.py
access_token = create_access_token(data={...})
refresh_token = create_refresh_token(data={...})
await self.repository.store_user_tokens(user_id, access_token, refresh_token)
```

CDC listener startup:
```python
# be/main.py
cdc_listener = PostgresListener(dsn, channel=cdc_settings.POSTGRES_LISTEN_CHANNEL)
cdc_listener.register_handler("users", BaseHandler())
await cdc_listener.start()
```

## D) LUỒNG CODE (Backend → Gateway)

### D.1 Backend (đọc theo luồng xử lý)
1) `be/main.py` — entrypoint, CORS, middleware, router, startup CDC.
2) `be/app/core/middleware.py` — log/trace cho request.
3) `be/app/deps/auth.py` — AuthGuard: verify JWT + check token DB + role.
4) `be/app/modules/auth/controllers.py` → `services.py` → `repositories.py` — luồng Auth.
5) `be/app/modules/users/controllers.py` → `services.py` → `repositories.py` — luồng Users.
6) `be/app/core/security.py` — JWT, hash/verify password.
7) `be/app/modules/cdc/*` — listener + handler CDC.

### D.2 API Gateway (đọc theo luồng xử lý)
1) `APIGateway/main.py` — entrypoint, middleware pipeline.
2) `APIGateway/app/routes.py` + `APIGateway/routes.json` — routing cơ bản.
3) `APIGateway/app/bff.py` + `APIGateway/bff_routes.json` — routing theo BFF.
4) `APIGateway/app/iam.py` — IAM auth (none/static/introspect).
5) `APIGateway/app/ratelimit.py` — rate limit theo IP/route.
6) `APIGateway/app/circuit_breaker.py` + `APIGateway/app/retry.py` — resilience.
7) `APIGateway/app/cache.py` — cache GET theo TTL.
8) `APIGateway/app/dashboard.py` + `APIGateway/app/stats.py` — admin/monitoring.
