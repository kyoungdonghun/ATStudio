-- Local sales sandbox only. Recording data must come from a verified catalog.
CREATE TABLE sales_recording (
    track_id BIGINT NOT NULL,
    audio_generation BIGINT NOT NULL,
    audio_sha256 CHAR(64) NOT NULL,
    isrc CHAR(12) NOT NULL,
    PRIMARY KEY (track_id, audio_generation)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE sales_license_period (
    license_id BIGINT NOT NULL,
    license_code VARCHAR(50) NOT NULL,
    user_id BIGINT NOT NULL,
    track_id BIGINT NOT NULL,
    quote_id VARCHAR(36),
    order_id VARCHAR(100) NOT NULL,
    plan_name VARCHAR(100) NOT NULL,
    user_type VARCHAR(32) NOT NULL,
    rights_scope TEXT NOT NULL,
    rights_version VARCHAR(128) NOT NULL,
    terms_version VARCHAR(128) NOT NULL,
    starts_on DATE NOT NULL,
    ends_on DATE NOT NULL,
    title VARCHAR(100) NOT NULL,
    isrc CHAR(12) NOT NULL,
    audio_generation BIGINT NOT NULL,
    audio_sha256 CHAR(64) NOT NULL,
    recorded_at DATETIME(6) NOT NULL,
    last_delivery_at DATETIME(6) NOT NULL,
    PRIMARY KEY (license_id, order_id),
    UNIQUE (user_id, track_id, order_id),
    UNIQUE (license_id, quote_id),
    FOREIGN KEY (quote_id) REFERENCES sales_order_period(quote_id),
    CHECK (starts_on <= ends_on)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Mutable projection. Paid snapshots and recorded grants remain immutable.
CREATE TABLE sales_entitlement (
    order_id VARCHAR(100) PRIMARY KEY,
    user_subscription_id BIGINT NOT NULL,
    cycle_start DATE NOT NULL,
    valid_from DATE NOT NULL,
    valid_until DATE NOT NULL,
    replaced_by VARCHAR(100) UNIQUE,
    revoked BOOLEAN NOT NULL DEFAULT FALSE,
    INDEX idx_entitlement_cycle (user_subscription_id, cycle_start)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE sales_entitlement_decision (
    refund_id BIGINT PRIMARY KEY,
    correction_id BIGINT NOT NULL UNIQUE,
    order_id VARCHAR(100) NOT NULL,
    valid_until DATE NOT NULL,
    revoked BOOLEAN NOT NULL,
    FOREIGN KEY (order_id) REFERENCES sales_entitlement(order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
