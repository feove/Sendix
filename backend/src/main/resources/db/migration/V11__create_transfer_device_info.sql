CREATE TABLE transfer_device_info (
    transfer_id UUID NOT NULL REFERENCES transfers(id) ON DELETE CASCADE,
    session_id UUID NOT NULL REFERENCES anonymous_sessions(id),
    device_type VARCHAR(24) NOT NULL,
    browser VARCHAR(40) NOT NULL,
    operating_system VARCHAR(40) NOT NULL,
    timezone VARCHAR(80) NOT NULL,
    location_label VARCHAR(80),
    PRIMARY KEY (transfer_id, session_id)
);
