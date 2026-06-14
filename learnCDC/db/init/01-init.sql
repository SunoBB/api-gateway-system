CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

\i /docker-entrypoint-initdb.d/schemas/user.sql
\i /docker-entrypoint-initdb.d/schemas/auth.sql
\i /docker-entrypoint-initdb.d/schemas/cdc_pgr.sql

INSERT INTO roles (name) VALUES
    ('admin'),
    ('user'),
    ('moderator')
ON CONFLICT (name) DO NOTHING;

INSERT INTO roles (name)
SELECT 'staff'
WHERE NOT EXISTS (SELECT 1 FROM roles WHERE name = 'staff');
