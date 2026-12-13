-- WI-20261201-ATS-007 additive migration for an approved retained database.
-- Execute once before running this build with Hibernate schema validation.
CREATE TABLE billing_mail_notices
(
    id           BIGINT         NOT NULL AUTO_INCREMENT,
    fingerprint  VARCHAR(64)    NOT NULL,
    user_id      BIGINT         NULL,
    event_key    VARCHAR(240)   NOT NULL,
    kind         ENUM ('PAYMENT_SUCCEEDED','CHANGE_CONFIRMED','RENEWAL_REMINDER','RENEWAL_FAILED',
                       'SUBSCRIPTION_STOPPED','CANCELLATION_REQUESTED','REFUND_SUCCEEDED','OPERATOR_RECONCILIATION') NOT NULL,
    details      VARCHAR(1500)  NOT NULL,
    status       ENUM ('PENDING','CLAIMED','ACCEPTED','UNKNOWN','SUPPRESSED') NOT NULL,
    created_at   DATETIME(6)    NOT NULL,
    updated_at   DATETIME(6)    NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_billing_mail_event (fingerprint),
    INDEX idx_billing_mail_pending (status, id),
    CONSTRAINT fk_billing_mail_owner FOREIGN KEY (user_id) REFERENCES users (id),
    CONSTRAINT ck_billing_mail_audience CHECK ((kind = 'OPERATOR_RECONCILIATION') = (user_id IS NULL))
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;
