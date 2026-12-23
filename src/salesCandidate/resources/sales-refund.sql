-- Additive candidate evidence only. B2 does not install this table.
CREATE TABLE sales_refund_case (
    refund_id BIGINT PRIMARY KEY, case_ref VARCHAR(64) NOT NULL,
    payment_id BIGINT NOT NULL, amount DECIMAL(12,2) NOT NULL,
    previous_amount DECIMAL(12,2) NOT NULL, balance_after DECIMAL(12,2) NOT NULL,
    received_kst DATETIME(6) NOT NULL, whole_months INT, used_extras DECIMAL(12,2), evidence_ref VARCHAR(64) NOT NULL,
    UNIQUE (payment_id, case_ref)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
