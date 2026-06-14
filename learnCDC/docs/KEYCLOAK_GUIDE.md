# Hướng dẫn triển khai Keycloak cho BE/Gateway

Mục tiêu: Keycloak làm IdP/Authorization Server; Gateway là PEP chính; BE chỉ kiểm tra tối thiểu.

## 0) Chọn vị trí verify token

Khuyến nghị:
- Gateway verify token: chuẩn kiến trúc, phù hợp nhiều service, dễ scale.
- BE verify token: phương án tối giản khi chưa có gateway hoặc chỉ 1-2 service.
- Frontend verify: không khuyến nghị (không thể bảo vệ tài nguyên server).

## 1) Dựng Keycloak bằng Docker

Có 2 cách chạy trong repo:

### Cách A: chạy riêng thư mục Keycloak
```bash
docker compose --env-file Keycloak/.env -f Keycloak/docker-compose.yml up -d
```

### Cách B: chạy từ docker-compose gốc
```bash
docker compose up -d keycloak keycloak-db
```

Truy cập admin console:
- URL: `http://localhost:8080`
- Tài khoản: xem `Keycloak/.env` (`KC_ADMIN_USER`, `KC_ADMIN_PASSWORD`)

## 2) Tạo realm + clients

Gợi ý cấu hình:
- Realm: `learncdc`
- Clients:
  - `web-client` (public, Auth Code + PKCE)
  - `api-gateway` (confidential, dùng cho introspection nếu cần)
  - `cdc-service` (confidential, dùng cho service-to-service)

Lưu ý:
- `web-client`: cấu hình Redirect URIs/Origins theo FE thực tế.
- `api-gateway`: tạo `client secret` để dùng với introspection.
- `cdc-service`: bật Client Credentials grant.

## 3) Roles, scopes, mappers

- Tạo realm roles: `admin`, `user`, `service`.
- Tạo client scopes nếu cần: `scope_self`, `scope_org`, `scope_all`.
- Mapper đưa roles vào token:
  - Realm roles -> `realm_access.roles`
  - Client roles -> `resource_access.{client}.roles`
- Nếu cần ABAC, thêm user attributes (vd: `org_id`) vào token claim.

## 4) Tích hợp Gateway (khuyến nghị)

### 4.1 Verify JWT offline bằng JWKS (khuyến nghị)

Gateway tự verify chữ ký và claims từ Keycloak:
- Issuer: `http://localhost:8080/realms/learncdc`
- JWKS: `http://localhost:8080/realms/learncdc/protocol/openid-connect/certs`

Checklist verify tối thiểu:
- `iss`, `aud`, `exp`, `nbf`
- map role/scope -> policy
- cache JWKS (TTL ngắn)

### 4.2 Introspection (cần client auth)

Endpoint:
- `http://localhost:8080/realms/learncdc/protocol/openid-connect/token/introspect`

Lưu ý:
- Keycloak yêu cầu client auth (Basic auth hoặc body `client_id/client_secret`).
- Gateway hiện chỉ gửi `{ "token": "<value>" }` và không gửi auth.
- Nếu dùng introspection, cần:
  - mở rộng `APIGateway/app/iam.py` để gửi Basic auth, hoặc
  - đặt một auth proxy phía trước.

### 4.3 Authorization header format

Gateway hiện dùng raw token từ header. Nếu client gửi dạng:
```
Authorization: Bearer <token>
```
cần strip prefix `Bearer ` trước khi verify hoặc introspect.

## 5) Tích hợp BE (defense-in-depth)

Khuyến nghị:
- BE chỉ verify tối thiểu (signature + `iss` + `exp`) hoặc tin tưởng Gateway.
- Chỉ enforce một số role/scope quan trọng, không tự quyết định authz chính.
- Service-to-service: dùng `cdc-service` lấy token bằng Client Credentials.

## 6) Test nhanh với curl

### 6.1 Token cho service (Client Credentials)
```bash
curl -X POST \
  "http://localhost:8080/realms/learncdc/protocol/openid-connect/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=cdc-service" \
  -d "client_secret=<secret>"
```

### 6.2 Gọi qua Gateway
```bash
curl -H "Authorization: Bearer <access_token>" \
  http://localhost:8000/api/v1/health
```

### 6.3 Test trực tiếp qua BE (Keycloak verify offline)

Chuẩn bị env cho BE:
```
KEYCLOAK_ISSUER=http://localhost:8080/realms/DreamChaserHub
KEYCLOAK_AUDIENCE=<client_id_cua_api>
```

Gọi endpoint test:
```bash
curl -H "Authorization: Bearer <access_token>" \
  http://localhost:8002/api/v1/auth/keycloak/me
```

### 6.4 Test bằng service tách riêng `be_keycloak/`

Repo đã có service tối giản để test Keycloak qua BE:
- Hướng dẫn: `be_keycloak/README.md`
- Endpoint test: `http://localhost:8003/api/v1/auth/keycloak/me`

## 7) Checklist ngắn cho production

- Bật HTTPS + cấu hình hostname chuẩn cho Keycloak.
- Rotating client secret định kỳ.
- Bật audit log ở Gateway (Allow/Deny).
- Theo dõi latency khi introspection (nếu dùng).

Tham khảo checklist chi tiết: `docs/KEYCLOAK_CHECKLIST.md`.
