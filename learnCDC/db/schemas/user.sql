-- Users table with all required authentication fields
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_name VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    phone_number VARCHAR(20),
    full_name VARCHAR(255),
    salt VARCHAR(255) NOT NULL,
    secret_key VARCHAR(255) NOT NULL,
    ip VARCHAR(45),
    is_locked BOOLEAN DEFAULT FALSE,
    locked_at TIMESTAMPTZ,
    lock_reason TEXT,
    unlocked_at TIMESTAMPTZ,
    unlock_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),
    deleted_at TIMESTAMPTZ
);

-- Roles table
CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(50) UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- User roles junction table
CREATE TABLE user_roles (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role_id UUID REFERENCES roles(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT now(),
    PRIMARY KEY(user_id, role_id)
);

-- Documents table (CV storage) with Firebase Storage support
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    file_url TEXT NOT NULL,
    original_filename VARCHAR(255),
    file_size INTEGER,
    uploaded_at TIMESTAMPTZ DEFAULT now(),
    deleted_at TIMESTAMPTZ,
    title VARCHAR(255),
    document_type VARCHAR(50) DEFAULT 'cv',
    file_name VARCHAR(255),
    mime_type VARCHAR(100),
    firebase_path TEXT,
    firebase_url TEXT,
    application_id UUID,
    file_path VARCHAR(500) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Constraints and validations
ALTER TABLE users ADD CONSTRAINT email_format
    CHECK (email ~* '^[A-Za-z0-9._%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,4}$');

ALTER TABLE users ADD CONSTRAINT username_length
    CHECK (LENGTH(user_name) >= 3 AND LENGTH(user_name) <= 30);

ALTER TABLE documents ADD CONSTRAINT IF NOT EXISTS chk_document_type
    CHECK (document_type IN ('cv', 'resume', 'cover_letter', 'transcript', 'certificate', 'other'));

-- Triggers for automatic timestamp updates
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_documents_updated_at
    BEFORE UPDATE ON documents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Views for active (non-deleted) records
CREATE VIEW active_users AS
SELECT * FROM users WHERE deleted_at IS NULL;

CREATE VIEW active_documents AS
SELECT * FROM documents WHERE deleted_at IS NULL;

-- Soft delete functions
CREATE OR REPLACE FUNCTION soft_delete_document(document_id UUID)
RETURNS VOID AS $$
BEGIN
    UPDATE documents SET deleted_at = now() WHERE id = document_id AND deleted_at IS NULL;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION restore_document(document_id UUID)
RETURNS VOID AS $$
BEGIN
    UPDATE documents SET deleted_at = NULL WHERE id = document_id;
END;
$$ LANGUAGE plpgsql;

-- Indexes for performance
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(user_name);
CREATE INDEX idx_users_phone ON users(phone_number);
CREATE INDEX idx_users_deleted_at ON users(deleted_at);
CREATE INDEX idx_documents_user_id ON documents(user_id);
CREATE INDEX idx_documents_deleted_at ON documents(deleted_at);
CREATE INDEX idx_users_active ON users(id) WHERE deleted_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_documents_document_type ON documents(document_type);
CREATE INDEX IF NOT EXISTS idx_documents_application_id ON documents(application_id);
CREATE INDEX IF NOT EXISTS idx_documents_created_at ON documents(created_at);
CREATE INDEX IF NOT EXISTS idx_documents_firebase_path ON documents(firebase_path);

-- Utility functions
CREATE OR REPLACE FUNCTION get_user_stats()
RETURNS TABLE (
    total_users BIGINT,
    active_users BIGINT,
    deleted_users BIGINT,
    locked_users BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        COUNT(*) as total_users,
        COUNT(*) FILTER (WHERE deleted_at IS NULL) as active_users,
        COUNT(*) FILTER (WHERE deleted_at IS NOT NULL) as deleted_users,
        COUNT(*) FILTER (WHERE is_locked = TRUE AND deleted_at IS NULL) as locked_users
FROM users;
END;
$$ LANGUAGE plpgsql;
