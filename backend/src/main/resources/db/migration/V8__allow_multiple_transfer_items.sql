
ALTER TABLE transfer_items
DROP CONSTRAINT transfer_items_transfer_id_key;

CREATE INDEX idx_transfer_items_transfer_id
ON transfer_items(transfer_id);
