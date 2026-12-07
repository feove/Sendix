ALTER TABLE transfers ADD COLUMN completed_at TIMESTAMPTZ;

-- Legacy completed packages predate this column; use their creation time.
UPDATE transfers SET completed_at = created_at
WHERE status = 'AVAILABLE';

CREATE INDEX idx_transfers_completed_at ON transfers(completed_at)
WHERE status = 'AVAILABLE';
