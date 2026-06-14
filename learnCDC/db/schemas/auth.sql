-- Refresh tokens table
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Password reset tokens table
CREATE TABLE password_reset_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- User tokens table
CREATE TABLE user_tokens (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    access_token TEXT NOT NULL,
    refresh_token TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

-- User OTPs table
CREATE TABLE user_otps (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    otp VARCHAR(6) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

-- Blacklisted tokens table
CREATE TABLE blacklisted_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    token TEXT NOT NULL,
    blacklisted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_user_tokens_expires ON user_tokens(expires_at);
CREATE INDEX idx_user_otps_expires ON user_otps(expires_at);
CREATE INDEX idx_blacklisted_tokens_token ON blacklisted_tokens(token);

-- Cleanup expired tokens
CREATE OR REPLACE FUNCTION cleanup_expired_tokens()
RETURNS VOID AS $$
BEGIN
    DELETE FROM refresh_tokens WHERE expires_at < now();
    DELETE FROM password_reset_tokens WHERE expires_at < now();
    DELETE FROM user_tokens WHERE expires_at < now();
    DELETE FROM user_otps WHERE expires_at < now();
    DELETE FROM blacklisted_tokens WHERE blacklisted_at < now() - INTERVAL '30 days';
END;
$$ LANGUAGE plpgsql;
