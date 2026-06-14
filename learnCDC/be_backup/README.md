# Backend Service

## Quick Start

```bash
# 1. Start Postgres
bash setup_cdc.sh

# 2. Install deps
pip install -r requirements.txt

# 3. Run
uvicorn main:app --reload
```

## CDC (PostgreSQL LISTEN/NOTIFY)

Apply schema + triggers:

```bash
psql -d scholarship_db -f ../db/schemas/master.sql
psql -d scholarship_db -f ../db/schemas/cdc_pgr.sql
```

Notes:
- Event table: `cdc_events` (durable)
- Channel: `db_changes`
- Listener config in `be/.env`: `POSTGRES_LISTEN_*`
