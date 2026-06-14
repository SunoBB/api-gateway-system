# =============================================================================
# 1. DATABASE TRIGGERS (SQL) - Chạy trong PostgreSQL
# =============================================================================


-- Event table để lưu CDC (durable)
CREATE TABLE IF NOT EXISTS cdc_events (
  id BIGSERIAL PRIMARY KEY,
  table_name TEXT NOT NULL,
  operation TEXT NOT NULL,
  payload JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Tạo function để notify khi có thay đổi
CREATE OR REPLACE FUNCTION notify_change()
RETURNS trigger AS $$
DECLARE
  payload JSON;
BEGIN
  -- Tạo payload tương tự Debezium
  IF TG_OP = 'DELETE' THEN
    payload = json_build_object(
      'operation', 'DELETE',
      'table', TG_TABLE_NAME,
      'before', row_to_json(OLD),
      'after', NULL,
      'timestamp', extract(epoch from now()) * 1000
    );
  ELSE
    payload = json_build_object(
      'operation', TG_OP,
      'table', TG_TABLE_NAME,
      'before', CASE WHEN TG_OP = 'UPDATE' THEN row_to_json(OLD) ELSE NULL END,
      'after', row_to_json(NEW),
      'timestamp', extract(epoch from now()) * 1000
    );
  END IF;

  -- Persist event for durability
  INSERT INTO cdc_events (table_name, operation, payload)
  VALUES (TG_TABLE_NAME, TG_OP, payload::jsonb);
  
  -- Gửi notification
  PERFORM pg_notify('db_changes', payload::text);
  
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER users_notify
  AFTER INSERT OR UPDATE OR DELETE ON users
  FOR EACH ROW EXECUTE FUNCTION notify_change();
