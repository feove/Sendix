ALTER TABLE transfers
ADD COLUMN receiver_session_id UUID
    REFERENCES anonymous_sessions(id);

UPDATE transfers
SET status = 'EXPIRED'
WHERE status = 'WAITING_FOR_RECEIVER'
  AND code_expires_at <= CURRENT_TIMESTAMP;

CREATE UNIQUE INDEX idx_unique_waiting_pairing_code
ON transfers(pairing_code)
WHERE status = 'WAITING_FOR_RECEIVER';
