# LearnCDC: API Gateway + CDC

Repo gồm 2 service tách biệt:

- `APIGateway/`: API Gateway (routing + rate limit + cache + retry + circuit breaker + IAM auth + dashboard)
- `be/`: Backend API (business logic + DB + CDC)

## CDC (PostgreSQL LISTEN/NOTIFY)

- Trigger ghi event vào `cdc_events` (durable) và `NOTIFY` qua channel `db_changes`.
- Listener tại backend nhận notify và dispatch vào handler.

Schema/trigger:
- `db/schemas/master.sql`
- `db/schemas/cdc_pgr.sql`

## Vận hành CDC (chi tiết)

Luồng dữ liệu:
1) `INSERT/UPDATE/DELETE` vào bảng (vd: `users`, `scholarships`, `notifications`)
2) Trigger `notify_change()` ghi vào `cdc_events`
3) Trigger `pg_notify('db_changes', payload)` gửi notify
4) Backend listener nhận notify → map vào `CDCEvent` → gọi handler

Cấu hình chính:
- `be/.env`: `POSTGRES_LISTEN_ENABLED`, `POSTGRES_LISTEN_CHANNEL`, `POSTGRES_LISTEN_DSN` (nếu rỗng dùng `DB_URL`)
- Trigger nằm trong `db/schemas/cdc_pgr.sql`

Kiểm tra nhanh:
```bash
psql -d scholarship_db -c "INSERT INTO users (user_name,email,password,salt,secret_key) VALUES ('u1','u1@example.com','x','s','k');"
```
Quan sát log backend có dòng `CDC Event: table=users, op=CDCOperation.CREATE`.

## API Gateway

- Route nội bộ theo `APIGateway/routes.json`
- BFF routing theo `APIGateway/bff_routes.json` (optional)
- Admin dashboard: `GET /admin/dashboard`
- OpenAPI: `GET /docs`

## Vận hành API Gateway (chi tiết)

Luồng request:
1) Client gọi Gateway
2) Gateway check rate limit → IAM auth → circuit breaker
3) (GET) cache hit/miss
4) Forward tới upstream theo route/BFF
5) (GET) cache response nếu hợp lệ → trả về client

### 🔁 Luồng request qua API Gateway – Giải thích chi tiết

#### 1️⃣ Client gọi Gateway

**Client là gì?**
- Trình duyệt (Web)
- Mobile App
- Frontend SPA
- Service khác (microservice → microservice)

Client **không gọi backend trực tiếp**, mà gọi Gateway.

**Gateway là gì?**
- Cửa ngõ duy nhất vào hệ thống backend
- Vai trò: bảo vệ, điều phối, chuẩn hóa request

#### 2️⃣ Gateway check Rate Limit → IAM Auth → Circuit Breaker

**2.1 Rate Limiting (Giới hạn tần suất)**
- *Rate limit* là giới hạn số request mà 1 client được gửi trong 1 khoảng thời gian  
  Ví dụ: 100 requests/phút/IP
- Mục đích: chống spam, chống DDoS, bảo vệ backend
- Vượt quá → trả `429 Too Many Requests`

**2.2 IAM Authentication (Xác thực & phân quyền)**
- *IAM* (Identity & Access Management): xác định ai đang gọi API và quyền hạn
- Thường dùng: JWT, OAuth2, API Key
- Gateway kiểm tra: token hợp lệ, token còn hạn, role phù hợp
- Sai → `401` hoặc `403`
- Gateway chỉ validate, không xử lý logic nghiệp vụ

**2.3 Circuit Breaker (Ngắt mạch bảo vệ)**
- Tự động ngắt request tới backend khi backend lỗi liên tục
- Tránh cascade failure và bảo vệ hệ thống
- Trạng thái:
  - Closed: hoạt động bình thường
  - Open: chặn request
  - Half-open: thử lại

#### 3️⃣ (GET) Cache hit / miss

**Cache là gì?**
- Lưu tạm response để dùng lại, tránh gọi backend không cần thiết
- Áp dụng cho GET, dữ liệu ít thay đổi

**Cache Hit**
- Có dữ liệu → trả luôn cho client  
  Nhanh, giảm tải backend

**Cache Miss**
- Không có dữ liệu → forward request tới backend

#### 4️⃣ Forward tới upstream theo route / BFF

**Upstream là gì?**
- Backend service xử lý thật sự  
  Ví dụ: `auth-service`, `user-service`, `order-service`

**Routing là gì?**
- Gateway quyết định route theo path  
  Ví dụ: `/api/users → user-service`

**BFF (Backend For Frontend)**
- Backend chuyên phục vụ 1 loại client (web/mobile)
- Gateway có thể route trực tiếp service hoặc route sang BFF

#### 5️⃣ (GET) Cache response hợp lệ → trả về client

**Cache response**
- Cache khi: status 200, dữ liệu hợp lệ, không nhạy cảm, TTL phù hợp
- Cache có thể là memory hoặc Redis

**Trả response**
- Gateway trả body/status/headers cho client  
- Client không cần biết backend nào xử lý

### 🧠 Tổng hợp vai trò Gateway trong flow

Thành phần | Vai trò
---|---
Rate limit | Bảo vệ
Auth | Kiểm soát truy cập
Circuit breaker | Ổn định hệ thống
Cache | Tăng hiệu năng
Routing | Điều phối
Logging | Quan sát

### 🧾 Câu mô tả chuẩn cho docs

API Gateway là cửa ngõ hệ thống, chịu trách nhiệm xác thực, giới hạn truy cập, định tuyến request, caching và bảo vệ backend services khỏi quá tải, trong khi business logic được xử lý hoàn toàn ở backend services.

## Setup API Gateway (chi tiết)

### 1) Cài và chạy
```bash
cd APIGateway
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

### 2) Cấu hình routing cơ bản
`APIGateway/routes.json`:
```json
{
  "routes": [
    {
      "prefix": "/api/v1",
      "service": "backend-service",
      "upstream": "http://localhost:8001"
    }
  ]
}
```

### 3) BFF (tuỳ chọn)
`APIGateway/bff_routes.json`:
```json
{
  "bffs": {
    "web": {
      "default_upstream": "http://localhost:8001",
      "routes": [
        { "prefix": "/api/v1", "service": "backend-service", "upstream": "http://localhost:8001" }
      ]
    }
  }
}
```
Chọn BFF bằng:
- Header: `X-BFF: web`
- Path: `/bff/web/api/v1/...`

### 4) IAM auth (tuỳ chọn)
```
GATEWAY_REQUIRE_AUTH=true
GATEWAY_IAM_MODE=static            # none | static | introspect
GATEWAY_IAM_HEADER=authorization
GATEWAY_IAM_STATIC_TOKEN=your_token
```
Hoặc dùng introspection:
```
GATEWAY_IAM_MODE=introspect
GATEWAY_IAM_INTROSPECT_URL=http://localhost:8001/api/v1/auth/introspect
```
Xem roadmap phân quyền tập trung tại `docs/ROADMAP_AUTHZ.md`.

### 5) Rate limit / Cache / Retry / Circuit breaker
```
GATEWAY_RATE_LIMIT_PER_MINUTE=120
GATEWAY_CACHE_ENABLED=true
GATEWAY_CACHE_TTL_SECONDS=30
GATEWAY_RETRY_ENABLED=true
GATEWAY_RETRY_MAX_ATTEMPTS=2
GATEWAY_CB_ENABLED=true
GATEWAY_CB_FAIL_THRESHOLD=5
GATEWAY_CB_TIMEOUT_SEC=30
```

### 6) Sanitize (header/payload)
```
GATEWAY_SANITIZE_REQUEST_HEADERS=authorization,cookie
GATEWAY_SANITIZE_RESPONSE_HEADERS=set-cookie
GATEWAY_SANITIZE_JSON_FIELDS=password,token,api_key,secret
GATEWAY_SANITIZE_REQUEST_BODY=false
GATEWAY_SANITIZE_RESPONSE_BODY=false
```

### 7) Logging
```
GATEWAY_LOG_LEVEL=INFO
GATEWAY_LOG_DIR=logs
```
Log file: `APIGateway/logs/YYYY-MM-DD.log`  
Gateway chỉ log metadata (không log body/token/PII).

### 8) Admin dashboard
- `GET /admin/health`
- `GET /admin/stats`
- `GET /admin/routes`
- `GET /admin/circuit`
- `GET /admin/dashboard`

Nếu cần bảo vệ admin:
```
GATEWAY_ADMIN_TOKEN=your_admin_token
```
Gửi header `X-Admin-Token: your_admin_token`

Routing:
- Mặc định đọc `APIGateway/routes.json`
- BFF: dùng header `X-BFF: web` hoặc path `/bff/web/...` để route theo `APIGateway/bff_routes.json`

Logging:
- Chỉ log metadata: method/path/status/ip/ua/latency/service/request_id
- Không log body/token

IAM:
- `GATEWAY_IAM_MODE=static|introspect|none`
- `static`: so sánh token với `GATEWAY_IAM_STATIC_TOKEN`
- `introspect`: POST tới `GATEWAY_IAM_INTROSPECT_URL`

Admin:
- `/admin/stats`, `/admin/routes`, `/admin/circuit`, `/admin/dashboard`
- Bảo vệ bằng `X-Admin-Token` nếu set `GATEWAY_ADMIN_TOKEN`

## Run locally

### 1) Backend

```bash
cd be
bash setup_cdc.sh
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

### 2) API Gateway

```bash
cd APIGateway
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Gateway routes are configured in `APIGateway/routes.json`.

## Notes

- Gateway only observes and forwards requests, does not touch DB or business logic.
- Backend uses PostgreSQL LISTEN/NOTIFY for CDC.
