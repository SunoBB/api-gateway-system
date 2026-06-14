# Roles Module Agents

## Overview
- Governs RBAC entities: role definitions, assignments, and authorization scaffolding.
- Supplies CRUD interfaces for admin teams to manage role catalog and user-role mappings.

## Core Agents
- **HTTP Controller (`controllers.py`)**: Routes under `/roles` for managing roles and `/roles/users` for assignments. Enforces admin/mod permissions via `AuthGuard`.
- **Role Service (`services.py`)**:
  - Validates payloads (`validators.py`) and ensures unique role names.
  - Provides CRUD operations, pagination, and assignment helpers, returning typed responses.
  - Supports user-role association creation and retrieval (`UserRoleCreate`, `UserRoleResponse`).
- **Repository (`repositories.py`)**:
  - AsyncPG queries for `roles`, `user_roles`, includes existence checks and pagination.
  - Handles soft deletes or status toggles if defined by schema.
- **Schemas (`schemas.py`)**: DTOs for creating/updating roles, role responses, user-role assignment contracts, and pagination metadata.
- **Validators (`validators.py`)**: Guarantees name/description constraints and prevents duplicate assignment entries.

## Critical Workflows
- **Role Creation**
  1. Controller verifies admin privileges, service validates uniqueness.
  2. Repository inserts record, service returns `RoleResponse`.
- **Role Listing**
  - Supports pagination with counts; packages responses with `has_next/prev` indicators.
- **User Role Assignment**
  - Validates user + role existence, performs upsert/insert, returns mapping for downstream use.

## Integrations & Dependencies
- Consumed by other modules (`AuthGuard`, `auth` workflows) to enforce authorization policies.
- Tied to `users` module through foreign key relationships.
- Shares error/response utilities with the broader codebase.

## Observability & Error Handling
- Logs significant actions via `loguru` (create/update/delete/assignment).
- Module-specific error codes (`ROLE_00X`) support monitoring and client feedback.

## Testing & Validation Checklist
- Unit: validator and repository uniqueness logic, assignment idempotency.
- Integration: route-level permission tests, verifying unauthorized users blocked from mutating roles.
- Regression: ensure role deletions/updates propagate cleanly to user-role relationships.
