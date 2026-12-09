-- M19: add receiver's two-character code checkpoint and first-class code snippets.
ALTER TABLE transfers
    ADD COLUMN verification_code_verified BOOLEAN NOT NULL DEFAULT FALSE;

-- Already-paired transfers created before M19 must not be retroactively blocked.
UPDATE transfers
   SET verification_code_verified = TRUE
 WHERE receiver_session_id IS NOT NULL;

ALTER TABLE transfer_items
    ADD COLUMN code_title VARCHAR(120),
    ADD COLUMN code_language VARCHAR(24);

ALTER TABLE transfer_items DROP CONSTRAINT IF EXISTS transfer_item_type_check;
ALTER TABLE transfer_items DROP CONSTRAINT IF EXISTS transfer_item_content_check;

ALTER TABLE transfer_items ADD CONSTRAINT transfer_item_type_check
    CHECK (item_type IN ('TEXT','FILE','CODE'));

ALTER TABLE transfer_items ADD CONSTRAINT transfer_item_content_check
    CHECK (
      (item_type='TEXT' AND text_content IS NOT NULL
       AND original_filename IS NULL AND media_type IS NULL
       AND storage_key IS NULL AND size_bytes IS NULL
       AND code_title IS NULL AND code_language IS NULL)
      OR
      (item_type='FILE' AND text_content IS NULL
       AND original_filename IS NOT NULL AND media_type IS NOT NULL
       AND storage_key IS NOT NULL AND size_bytes BETWEEN 1 AND 10485760
       AND code_title IS NULL AND code_language IS NULL)
      OR
      (item_type='CODE' AND text_content IS NOT NULL AND code_title IS NOT NULL
       AND code_language IN ('python','java','bash','javascript','typescript','json','html','css','sql','text')
       AND original_filename IS NULL AND media_type IS NULL
       AND storage_key IS NULL AND size_bytes IS NULL)
    );
