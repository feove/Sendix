
CREATE TABLE transfer_items (
    id UUID PRIMARY KEY,

    transfer_id UUID NOT NULL UNIQUE
        REFERENCES transfers(id),

    item_type VARCHAR(16) NOT NULL,
    text_content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,

    CONSTRAINT transfer_item_type_check
        CHECK (item_type = 'TEXT'),

    CONSTRAINT transfer_text_length_check
        CHECK (char_length(text_content) BETWEEN 1 AND 10000)
);
