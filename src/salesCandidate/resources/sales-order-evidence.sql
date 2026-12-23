-- Local sales candidate, additive. Do not load in B2.
CREATE TABLE sales_order_quote (
    quote_id VARCHAR(36) PRIMARY KEY, order_id VARCHAR(100) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL, subscription_id BIGINT NOT NULL, plan_name VARCHAR(30) NOT NULL,
    user_type VARCHAR(20) NOT NULL, rights_scope VARCHAR(512) NOT NULL,
    rights_version VARCHAR(48) NOT NULL, terms_version VARCHAR(48) NOT NULL,
    price_version VARCHAR(100) NOT NULL, monthly_list_price DECIMAL(12,2) NOT NULL,
    download_per_day INT NOT NULL, max_whitelist_channels INT NOT NULL, max_playlists INT NOT NULL,
    billing_cycle VARCHAR(20) NOT NULL, amount DECIMAL(12,2) NOT NULL, currency VARCHAR(3) NOT NULL,
    next_date DATE NOT NULL, next_amount DECIMAL(12,2) NOT NULL,
    cancellation_method VARCHAR(255) NOT NULL, confirmations VARCHAR(2000) NOT NULL,
    renewal_consent VARCHAR(512) NOT NULL, expires_at DATETIME(6) NOT NULL,
    quoted_at DATETIME(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE sales_order_consent (
    quote_id VARCHAR(36) PRIMARY KEY, accepted_at DATETIME(6) NOT NULL,
    confirmation_mask INT NOT NULL CHECK (confirmation_mask = 31),
    renewal_accepted BOOLEAN NOT NULL CHECK (renewal_accepted = TRUE),
    FOREIGN KEY (quote_id) REFERENCES sales_order_quote(quote_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE sales_order_period (
    quote_id VARCHAR(36) PRIMARY KEY, user_subscription_id BIGINT NOT NULL,
    starts_on DATE NOT NULL, ends_on DATE NOT NULL,
    FOREIGN KEY (quote_id) REFERENCES sales_order_consent(quote_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Renewal and upgrade terms are captured before submitting the first attempt.
-- A retry or later reconciliation must never replace these values.
CREATE TABLE sales_order_terms (
    order_id VARCHAR(100) PRIMARY KEY, purpose VARCHAR(30) NOT NULL,
    user_subscription_id BIGINT NOT NULL, priced_on DATE NOT NULL,
    user_id BIGINT NOT NULL, subscription_id BIGINT NOT NULL, plan_name VARCHAR(30) NOT NULL,
    user_type VARCHAR(20) NOT NULL, rights_scope VARCHAR(512) NOT NULL,
    rights_version VARCHAR(48) NOT NULL, terms_version VARCHAR(48) NOT NULL,
    price_version VARCHAR(100) NOT NULL, monthly_list_price DECIMAL(12,2) NOT NULL,
    download_per_day INT NOT NULL, max_whitelist_channels INT NOT NULL, max_playlists INT NOT NULL,
    billing_cycle VARCHAR(20) NOT NULL, amount DECIMAL(12,2) NOT NULL, currency VARCHAR(3) NOT NULL,
    CHECK (monthly_list_price > 0 AND ((purpose='RENEWAL' AND amount>0) OR (purpose='UPGRADE' AND amount>=0)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE sales_payment_period (
    order_id VARCHAR(100) PRIMARY KEY, purpose VARCHAR(30) NOT NULL,
    user_subscription_id BIGINT NOT NULL, starts_on DATE NOT NULL, ends_on DATE NOT NULL,
    approved_at VARCHAR(64), confirmed_kst DATETIME(6) NOT NULL,
    user_id BIGINT NOT NULL, subscription_id BIGINT NOT NULL, plan_name VARCHAR(30) NOT NULL,
    user_type VARCHAR(20) NOT NULL, rights_scope VARCHAR(512) NOT NULL,
    rights_version VARCHAR(48) NOT NULL, terms_version VARCHAR(48) NOT NULL,
    price_version VARCHAR(100) NOT NULL, monthly_list_price DECIMAL(12,2) NOT NULL,
    download_per_day INT NOT NULL, billing_cycle VARCHAR(20) NOT NULL,
    amount DECIMAL(12,2) NOT NULL, currency VARCHAR(3) NOT NULL,
    CHECK (ends_on >= starts_on AND monthly_list_price > 0 AND amount >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
