-- Master schema entrypoint
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Common function for updated_at columns
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

\i db/schemas/user.sql
\i db/schemas/auth.sql

-- Insert default roles
INSERT INTO roles (name) VALUES
    ('admin'),
    ('user'),
    ('moderator')
ON CONFLICT (name) DO NOTHING;

-- Ensure staff role exists
INSERT INTO roles (name)
SELECT 'staff'
WHERE NOT EXISTS (SELECT 1 FROM roles WHERE name = 'staff');

-- =============================================
-- MIGRATION SCRIPT TO UPDATE EXISTING DATABASE
-- =============================================
DO $$
BEGIN
    -- Add user_name column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'user_name') THEN
        ALTER TABLE users ADD COLUMN user_name VARCHAR(255);
        UPDATE users SET user_name = 'user_' || id::text WHERE user_name IS NULL;
        ALTER TABLE users ALTER COLUMN user_name SET NOT NULL;
        ALTER TABLE users ADD CONSTRAINT users_user_name_unique UNIQUE (user_name);
    END IF;

    -- Add phone_number column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'phone_number') THEN
        ALTER TABLE users ADD COLUMN phone_number VARCHAR(20);
    END IF;

    -- Add salt column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'salt') THEN
        ALTER TABLE users ADD COLUMN salt VARCHAR(255);
        UPDATE users SET salt = encode(gen_random_bytes(32), 'hex') WHERE salt IS NULL;
        ALTER TABLE users ALTER COLUMN salt SET NOT NULL;
    END IF;

    -- Add secret_key column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'secret_key') THEN
        ALTER TABLE users ADD COLUMN secret_key VARCHAR(255);
        UPDATE users SET secret_key = encode(gen_random_bytes(32), 'hex') WHERE secret_key IS NULL;
        ALTER TABLE users ALTER COLUMN secret_key SET NOT NULL;
    END IF;

    -- Add ip column
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'ip') THEN
        ALTER TABLE users ADD COLUMN ip VARCHAR(45);
    END IF;

    -- Add additional user columns for lock functionality
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'locked_at') THEN
        ALTER TABLE users ADD COLUMN locked_at TIMESTAMPTZ;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'lock_reason') THEN
        ALTER TABLE users ADD COLUMN lock_reason TEXT;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'unlocked_at') THEN
        ALTER TABLE users ADD COLUMN unlocked_at TIMESTAMPTZ;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'users' AND column_name = 'unlock_reason') THEN
        ALTER TABLE users ADD COLUMN unlock_reason TEXT;
    END IF;

    -- Add Firebase Storage fields to documents table
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'documents' AND column_name = 'title') THEN
        ALTER TABLE documents ADD COLUMN title VARCHAR(255);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'documents' AND column_name = 'document_type') THEN
        ALTER TABLE documents ADD COLUMN document_type VARCHAR(50) DEFAULT 'cv';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'documents' AND column_name = 'file_name') THEN
        ALTER TABLE documents ADD COLUMN file_name VARCHAR(255);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'documents' AND column_name = 'mime_type') THEN
        ALTER TABLE documents ADD COLUMN mime_type VARCHAR(100);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'documents' AND column_name = 'firebase_path') THEN
        ALTER TABLE documents ADD COLUMN firebase_path TEXT;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'documents' AND column_name = 'firebase_url') THEN
        ALTER TABLE documents ADD COLUMN firebase_url TEXT;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'documents' AND column_name = 'application_id') THEN
        ALTER TABLE documents ADD COLUMN application_id UUID;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'documents' AND column_name = 'file_path') THEN
        ALTER TABLE documents ADD COLUMN file_path VARCHAR(500) NOT NULL DEFAULT '';
    END IF;
END $$;

-- Fix user_tokens table user_id type
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_name = 'user_tokens' AND column_name = 'user_id'
               AND data_type = 'character varying') THEN
        DROP TABLE IF EXISTS user_tokens;
        CREATE TABLE user_tokens (
            user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            access_token TEXT NOT NULL,
            refresh_token TEXT NOT NULL,
            created_at TIMESTAMPTZ DEFAULT NOW(),
            expires_at TIMESTAMPTZ NOT NULL
        );
    END IF;
END $$;

-- Fix user_otps table user_id type
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_name = 'user_otps' AND column_name = 'user_id'
               AND data_type = 'character varying') THEN
        DROP TABLE IF EXISTS user_otps;
        CREATE TABLE user_otps (
            user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            otp VARCHAR(6) NOT NULL,
            created_at TIMESTAMPTZ DEFAULT NOW(),
            expires_at TIMESTAMPTZ NOT NULL
        );
    END IF;
END $$;

-- =============================================
-- SOFT DELETE FUNCTIONS
-- =============================================
CREATE OR REPLACE FUNCTION soft_delete_user_cascade(user_id UUID)
RETURNS VOID AS $$
BEGIN
    UPDATE users SET deleted_at = now() WHERE id = user_id AND deleted_at IS NULL;
    UPDATE documents SET deleted_at = now() WHERE user_id = user_id AND deleted_at IS NULL;

    DELETE FROM user_roles WHERE user_id = user_id;
    DELETE FROM refresh_tokens WHERE user_id = user_id;
    DELETE FROM password_reset_tokens WHERE user_id = user_id;
    DELETE FROM user_tokens WHERE user_id = user_id;
    DELETE FROM user_otps WHERE user_id = user_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION restore_user(user_id UUID)
RETURNS VOID AS $$
BEGIN
    UPDATE users SET deleted_at = NULL WHERE id = user_id;
    UPDATE documents SET deleted_at = NULL WHERE user_id = user_id;
END;
$$ LANGUAGE plpgsql;

-- =============================================
-- CLEANUP AND MAINTENANCE FUNCTIONS
-- =============================================
CREATE OR REPLACE FUNCTION cleanup_old_deleted_records()
RETURNS VOID AS $$
BEGIN
    DELETE FROM users WHERE deleted_at < now() - INTERVAL '30 days';
    DELETE FROM documents WHERE deleted_at < now() - INTERVAL '30 days';
END;
$$ LANGUAGE plpgsql;
