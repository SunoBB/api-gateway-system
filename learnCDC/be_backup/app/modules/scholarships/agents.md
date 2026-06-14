# Scholarships Module Agents

## Overview
- Core catalog for scholarship opportunities including metadata, eligibility, deadlines, and stats.
- Powers search, filtering, owner management, and recommendation surfaces around scholarships.

## Core Agents
- **HTTP Controller (`controllers.py`)**: Routes for CRUD, search, filters, owner dashboards, bulk operations, and public listing endpoints. Enforces role scopes for creation/update.
- **Scholarship Service (`services.py`)**:
  - Validates create/update payloads (title, deadlines, monetary values) using `validators.py`.
  - Auto-inferrs country information when missing via `country_inference.py` heuristics.
  - Manages CRUD responses, personal listings (`list_my_scholarships`), public search (`get_scholarships`), and advanced filters.
  - Logs key actions through `log_activity` for auditing.
- **Repository (`repositories.py`)**:
  - Implements rich querying using AsyncPG: full-text search, filtering by country/status/cost, stats (views, favorites, applications), and owner-specific retrieval.
  - Maintains relational joins to organizations, documents, favorites, and applications.
- **Models (`models.py`)**: SQLAlchemy entities for scholarships, requirements, benefits, and related metadata enabling ORM access when needed.
- **Schemas (`schemas.py`)**: Pydantic representations for create/update/response, stats views (`ScholarshipWithStats`), list filters, suggestion payloads, and pagination wrappers.
- **Validators (`validators.py`)**: Business checks covering deadlines, funding ranges, URL formats, and required fields.
- **Country Inference (`country_inference.py`)**: NLP heuristics leveraging title, location, description, and URLs to guess country codes when users omit them.

## Critical Workflows
- **Create Scholarship**
  1. Controller authenticates owner (admin/mod/partner), service validates data.
  2. Optional country inference enriches payload.
  3. Repository persists record with owner ID and returns sanitized response.
- **Search & Filtering**
  - Repository executes complex queries using filter DTO; service packages results with pagination and metadata.
  - Supports sorting (deadline, created), cost thresholds, status toggles, text search.
- **Owner Dashboard**
  - `list_my_scholarships` retrieves author-specific records with filtering by status or search query.
- **Statistics & Analytics**
  - Service provides aggregated counters for dashboard tiles (applications, favorites, deadlines) and returns `ScholarshipWithStats` composed from repository joins.
- **Recommendation Hooks**
  - Interacts with documents/applications modules to suggest scholarships based on analyzed CV data (`ScholarshipSuggestion`).

## Integrations & Dependencies
- Ties into `organizations` for provider metadata, `favorites` for bookmarks, `applications` for counts, `documents` for attachments.
- Utilizes shared utilities for responses and activity logging.
- Country inference may rely on external datasets loaded within module.

## Observability & Error Handling
- `loguru` logging for create/update/list flows keyed by scholarship ID.
- Distinct error codes (`SCHOLARSHIP_00X`) for troubleshooting.
- Graceful fallbacks when inference fails (logs debug message, leaves country unchanged).

## Testing & Validation Checklist
- Unit: validators (deadlines, funding ranges), country inference heuristics, repository filter paths.
- Integration: create → update → list → stats pipeline with realistic DB fixtures.
- Performance: evaluate search queries under large dataset; ensure pagination and text search remain performant.
