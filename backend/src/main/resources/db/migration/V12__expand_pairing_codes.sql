-- 12 hex digits = 48 bits of entropy; previous two-digit codes were guessable.
-- Preserve existing transfer records. Flyway applies this before JPA schema validation.
ALTER TABLE transfers ALTER COLUMN pairing_code TYPE VARCHAR(12);

CREATE INDEX IF NOT EXISTS idx_transfers_waiting_pairing_code
    ON transfers (pairing_code)
    WHERE status = 'WAITING_FOR_RECEIVER';
