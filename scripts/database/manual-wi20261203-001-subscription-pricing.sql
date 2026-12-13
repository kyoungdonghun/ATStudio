-- WI-20261203-ATS-001. Apply once with the approved sales schema migration before enabling sales notices.
CREATE TABLE subscription_price_changes (
    id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    subscription_id BIGINT NOT NULL,
    billing_cycle ENUM ('MONTHLY','YEARLY') NOT NULL,
    previous_amount DECIMAL(10,2) NOT NULL,
    new_amount DECIMAL(10,2) NOT NULL,
    effective_on DATE NOT NULL,
    announced_by BIGINT NOT NULL,
    UNIQUE KEY uq_plan_cycle_effective (subscription_id,billing_cycle,effective_on),
    CONSTRAINT fk_price_change_plan FOREIGN KEY (subscription_id) REFERENCES subscriptions(id),
    CONSTRAINT fk_price_change_actor FOREIGN KEY (announced_by) REFERENCES users(id),
    CONSTRAINT ck_price_increase CHECK (new_amount > previous_amount AND previous_amount >= 0)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;

CREATE TABLE subscription_price_decisions (
    id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    owner_id BIGINT NOT NULL,
    change_id BIGINT NOT NULL,
    choice ENUM ('ACCEPT','DECLINE','WITHDRAW','NEW_CHECKOUT','PLAN_SELECTION') NOT NULL,
    recorded_at DATETIME(6) NOT NULL,
    checkout_order VARCHAR(100) NULL,
    INDEX idx_price_decision_owner_change (owner_id,change_id,id),
    CONSTRAINT fk_price_decision_owner FOREIGN KEY (owner_id) REFERENCES users(id),
    CONSTRAINT fk_price_decision_change FOREIGN KEY (change_id) REFERENCES subscription_price_changes(id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;
