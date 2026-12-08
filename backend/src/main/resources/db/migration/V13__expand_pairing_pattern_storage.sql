-- Existing 'pairing_code' remains named for backward DB compatibility but now
-- stores a 64-character HMAC-SHA256 digest. NEVER put raw patterns in this column.
-- V12 already added the index; retain it for exact active-pattern lookups.
ALTER TABLE transfers ALTER COLUMN pairing_code TYPE VARCHAR(64);
