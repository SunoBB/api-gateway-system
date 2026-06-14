# Roadmap phân quyền tập trung (RBAC + scope/ABAC)

Mục tiêu: tách xác thực (authn) khỏi phân quyền (authz), đưa quyết định quyền về PDP tập trung,
giảm logic quyền rải rác trong gateway/BE, đồng thời hỗ trợ scope và policy theo thuộc tính (ABAC).

## Phase 0: Rà soát và chuẩn hoá
- Thống kê tất cả điểm kiểm tra quyền hiện tại (Gateway IAM + AuthGuard ở BE).
- Chuẩn hoá tài nguyên (resources) và hành động (actions) theo route.
- Chốt mô hình scope (vd: `self`, `org`, `all`) và thuộc tính cần cho ABAC.

## Phase 1: Mô hình dữ liệu quyền
- Bảng `permissions` (resource/action) và `role_permissions`.
- Bảng `scopes` + `permission_scopes`.
- Bảng `policies` (condition JSON) và `user_attributes`.

## Phase 2: Xây PDP (Policy Decision Point)
- Service trung tâm trả Allow/Deny + reason + matched policy.
- Có cache quyết định quyền ngắn hạn ở gateway (TTL).
- Chuẩn hoá claims token: `roles`, `scopes`, `attrs`.

## Phase 3: PEP ở Gateway + BE
- Gateway gọi PDP cho mọi route cần authz.
- BE giữ kiểm tra tối thiểu (defense-in-depth), không tự quyết định chính.

## Phase 4: Migration dữ liệu
- Map role hiện tại -> permissions + scope mặc định.
- Backfill user attributes cho ABAC.
- Chuẩn hoá audit log cho quyết định quyền.

## Phase 5: Cutover
- Bỏ dần logic phân quyền rải rác trong từng module.
- Bổ sung test regression cho policy.

## Mapping khung mẫu (route -> permission + scope)
- `POST /api/v1/auth/login` -> `auth:login` (public)
- `POST /api/v1/auth/register` -> `auth:register` (public)
- `GET /api/v1/users/{id}` -> `user:read` + scope `self|all`
- `POST /api/v1/users` -> `user:create` + scope `org|all`
- `PUT /api/v1/users/{id}` -> `user:update` + scope `self|all`
- `DELETE /api/v1/users/{id}` -> `user:delete` + scope `all`
- `GET /api/v1/roles` -> `role:read` + scope `all`
- `POST /api/v1/roles` -> `role:create` + scope `all`
- `POST /api/v1/roles/assign` -> `role:assign` + scope `org|all`

## Checklist triển khai Keycloak theo mô hình Gateway + Auth tập trung
- Xem chi tiết tại `docs/KEYCLOAK_CHECKLIST.md`.
- Gateway làm PEP chính: verify JWT (JWKS) và/hoặc gọi introspect.
- Keycloak làm IdP/Authorization Server: quản lý realm, roles, scopes.

## Các phần cần phát triển tiếp
- Chuẩn hoá danh sách routes và mapping đầy đủ cho toàn bộ API.
- Xây PDP service (có thể tự viết hoặc tích hợp OPA/Casbin/Keycloak).
- Thiết kế schema chi tiết + migration script.
- Thêm middleware cache quyết định quyền ở Gateway.
- Thêm audit log (decision log) và dashboard theo dõi policy.

## Những mục nên tinh giản (để giảm phức tạp/chi phí)

### 1) Tinh giản roadmap (để gọn và dễ triển khai)
- Gộp Phase 2 + 3 thành một: triển khai PDP tối thiểu và PEP tại Gateway cùng lúc.
- Trì hoãn ABAC, chỉ làm RBAC + scope trước; policy theo thuộc tính đưa vào phase sau.
- Chưa cần audit log chi tiết, chỉ log Allow/Deny cơ bản.

### 2) Tối ưu chi phí/độ phức tạp triển khai
- Dùng schema RBAC tối thiểu (permissions, role_permissions) trước.
- Bỏ bảng `permission_scopes` nếu scope chỉ là claim trong token.
- Không xây PDP riêng ngay: tạm thời triển khai rule engine trong Gateway.
- Cache quyết định quyền in-memory, tránh Redis/DB trong giai đoạn đầu.

### 3) Lược bỏ/điều chỉnh trong tài liệu DB
- Trong `db/readme.md`, ưu tiên giữ: bảng chính, ràng buộc cốt lõi, các trigger/CDC.
- Có thể rút gọn các phần dài như: ví dụ SQL chi tiết, bảng mô tả lặp lại,
  hoặc các mục ít dùng (views, stored procedures) nếu chưa triển khai.
