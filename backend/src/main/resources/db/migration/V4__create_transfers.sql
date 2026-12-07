
CREATE TABLE transfers (
    id UUID PRIMARY KEY,

    sender_session_id UUID NOT NULL
        REFERENCES anonymous_sessions(id),

    pairing_code VARCHAR(8) NOT NULL,

    status VARCHAR(32) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL,
    code_expires_at TIMESTAMPTZ NOT NULL,

    CONSTRAINT transfer_code_expiration_check
        CHECK (code_expires_at > created_at)
);

CREATE INDEX idx_transfers_sender
    ON transfers(sender_session_id);

CREATE INDEX idx_transfers_pairing_code
    ON transfers(pairing_code);
