# Checklist triển khai Keycloak theo mô hình Gateway + Auth tập trung

Hướng dẫn đầy đủ: `docs/KEYCLOAK_GUIDE.md`.

Mục tiêu: Keycloak làm hệ thống xác thực tập trung; Gateway là PEP chính; BE chỉ kiểm tra tối thiểu.

## 1) Dựng Keycloak
- Triển khai Keycloak + DB (Postgres) ở môi trường dev/staging/prod.
- Xác định URL: `KEYCLOAK_BASE_URL` và realm.

## 2) Tạo realm và clients
- Tạo realm: `learncdc` (tên tuỳ ý).
- Tạo client cho frontend (public): `web-client` (Auth Code + PKCE).
- Tạo client cho gateway (confidential) nếu cần introspect: `api-gateway`.
- Tạo client cho service-to-service: `cdc-service` (Client Credentials).

## 3) Roles và scopes
- Tạo realm roles: `admin`, `user`, `service`.
- Tạo client scopes (nếu cần): `scope_self`, `scope_org`, `scope_all`.
- Gán roles/scopes cho user và service account.

## 4) Mapper cho claims
- Thêm mapper để đưa roles vào token:
  - Realm roles -> `realm_access.roles`
  - Client roles -> `resource_access.{client}.roles`
- Thêm mapper đưa scopes vào claim `scope` nếu dùng client scopes.
- Nếu cần ABAC: thêm user attributes vào token (vd: `org_id`, `department`).

## 5) Cấu hình Gateway (PEP chính)
- Verify JWT offline bằng JWKS:
  - JWKS: `.../realms/{realm}/protocol/openid-connect/certs`
  - Validate `iss`, `aud`, `exp`.
- Hoặc gọi introspection (nếu cần):
  - Endpoint: `.../protocol/openid-connect/token/introspect`
  - Dùng `client_id` + `client_secret` của `api-gateway`.
- Map route -> permission + scope (RBAC + scope).
- Cache JWKS và/hoặc kết quả policy trong thời gian ngắn.

## 6) Cấu hình BE (defense-in-depth)
- Verify JWT tối thiểu (public key/JWKS) hoặc tin tưởng header từ Gateway.
- Chỉ enforce một vài scope/role cơ bản.

## 7) Luồng service-to-service
- `cdc-service` dùng Client Credentials lấy token.
- Token có role `service` và scope cần thiết.
- Gateway kiểm tra role/scope tương ứng.

## 8) Kiểm thử cơ bản
- Đăng nhập -> nhận access token -> gọi Gateway.
- Kiểm tra route cần role/scopes khác nhau.
- Kiểm tra token hết hạn và refresh (nếu dùng refresh token).

## 9) Vận hành
- Rotating client secret theo chu kỳ.
- Audit log: log Allow/Deny (tối thiểu) ở Gateway.
- Theo dõi latency introspection nếu dùng introspect.
