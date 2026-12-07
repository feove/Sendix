ALTER TABLE transfer_items
    ALTER COLUMN text_content DROP NOT NULL,
    ADD COLUMN original_filename VARCHAR(255),
    ADD COLUMN media_type VARCHAR(100),
    ADD COLUMN storage_key VARCHAR(80),
    ADD COLUMN size_bytes BIGINT;

ALTER TABLE transfer_items DROP CONSTRAINT transfer_item_type_check;
ALTER TABLE transfer_items ADD CONSTRAINT transfer_item_type_check
    CHECK (item_type IN ('TEXT', 'FILE'));

ALTER TABLE transfer_items ADD CONSTRAINT transfer_item_content_check
    CHECK (
        (item_type = 'TEXT' AND text_content IS NOT NULL
            AND original_filename IS NULL AND media_type IS NULL
            AND storage_key IS NULL AND size_bytes IS NULL)
        OR
        (item_type = 'FILE' AND text_content IS NULL
            AND original_filename IS NOT NULL AND media_type IS NOT NULL
            AND storage_key IS NOT NULL AND size_bytes BETWEEN 1 AND 10485760)
    );

CREATE UNIQUE INDEX idx_transfer_items_storage_key
    ON transfer_items(storage_key) WHERE storage_key IS NOT NULL;
