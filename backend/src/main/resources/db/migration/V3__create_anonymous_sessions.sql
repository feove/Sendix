CREATE TABLE anonymous_sessions (
    id UUID PRIMARY KEY,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,

    CONSTRAINT session_expiration_check
        CHECK (expires_at > created_at)
);

CREATE INDEX idx_anonymous_sessions_expires_at
    ON anonymous_sessions(expires_at);