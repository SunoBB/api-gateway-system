# Executive Summary — API Gateway, Backend, CDC

## 1) Mục tiêu
- Đặt Gateway làm cửa ngõ duy nhất để bảo vệ, định tuyến và quan sát traffic.
- Backend phục vụ nghiệp vụ Auth/Users và phát CDC theo LISTEN/NOTIFY.
- Tăng ổn định, giảm tải backend, cho phép mở rộng theo BFF.

## 2) Kiến trúc tổng quan
- **API Gateway**: routing, rate limit, cache, retry, circuit breaker, IAM, admin/dashboard.
- **Backend**: xử lý nghiệp vụ Auth/Users + listener CDC.
- **Database**: PostgreSQL + trigger ghi `cdc_events` và NOTIFY `db_changes`.

## 3) Luồng request chính (GW)
1) Client -> Gateway.
2) Gateway: rate limit -> IAM -> circuit breaker -> cache (GET).
3) Gateway forward tới backend theo route/BFF.
4) Backend xử lý và trả response.
5) Gateway trả response + log metadata.

## 4) CDC LISTEN/NOTIFY
1) Backend ghi DB.
2) Trigger CDC ghi `cdc_events` + NOTIFY `db_changes`.
3) `PostgresListener` nhận event và gọi handler.

## 5) Chức năng đã hoàn thành
- Routing/BFF theo `routes.json`, `bff_routes.json`.
- Rate limit theo IP + route.
- Cache GET (TTL), retry method an toàn.
- Circuit breaker theo service.
- IAM auth (none/static/introspect).
- Admin dashboard + OpenAPI.
- Logging metadata (không log body/token/PII).

## 6) Kết quả demo
- Rate limit: `429` + `rate_limited` tăng trong `/admin/stats`.
- Circuit: `503` + `opened_at` trong `/admin/circuit`.
- Cache: `cache_hits` tăng, latency giảm.

## 7) Hạn chế & đề xuất
- LISTEN/NOTIFY không đảm bảo delivery 100% (phù hợp realtime nhẹ).
- Đề xuất: metrics Prometheus, tracing end-to-end, Redis shared cache/rate limit, test E2E.

---

## Diagram kiến trúc (Mermaid)
```mermaid
flowchart LR
    C[Client] --> GW[API Gateway]
    GW -->|routing/BFF| BE[Backend Auth/Users]
    BE --> DB[(PostgreSQL)]
    DB -->|Trigger CDC| CDC[cdc_events + NOTIFY db_changes]
    CDC --> L[PostgresListener]
    L --> H[CDC Handlers]

    subgraph Gateway Pipeline
        RL[Rate Limit] --> IAM[IAM Auth] --> CB[Circuit Breaker] --> CACHE[Cache GET]
    end
    GW --> RL
```

## Code Map (GW)
🔴 CORE - Phải hiểu (20% effort → 80% hiểu biết)
📁 app/
  ├── 🔴 __init__.py        # Điểm khởi động app
  ├── 🔴 routes.py          # Định nghĩa tất cả API endpoints
  ├── 🔴 config.py          # Cấu hình toàn bộ hệ thống
  └── 🔴 bff.py             # Logic BFF routing (nếu đây là core business)
🟡 SUPPORT - Hiểu sơ qua (đọc khi cần)
📁 app/
  ├── 🟡 iam.py             # Xác thực (đã hiểu rồi ✅)
  ├── 🟡 interceptors/      # Middleware xử lý request
  ├── 🟡 ratelimit.py       # Rate limiting
  ├── 🟡 circuit_breaker.py # Fault tolerance
  └── 🟡 retry.py           # Retry logic
🟢 UTILITY - Đọc khi debug (ít quan trọng)
📁 app/
  ├── 🟢 cache.py           # Cache layer
  ├── 🟢 stats.py           # Metrics/logging
  ├── 🟢 dashboard.py       # Admin dashboard
  └── 🟢 __pycache__/       # Ignore (file compiled)

