-- Additive migration for the existing approved database before schema validation.
-- Existing signup evidence remains immutable; no recipient or campaign is created by this migration.
CREATE TABLE mail_campaigns (
    id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    kind ENUM('TERMS','ADVERSE_TERMS','PRIVACY','MARKETING') NOT NULL,
    audience ENUM('MEMBERS','SUBSCRIBERS','PLAN') NOT NULL,
    plan_id BIGINT NULL,
    revision VARCHAR(80) NOT NULL,
    title VARCHAR(120) NOT NULL,
    details VARCHAR(3200) NOT NULL,
    send_on DATE NOT NULL, effective_on DATE NOT NULL,
    state ENUM('DRAFT','PUBLISHED') NOT NULL,
    created_by BIGINT NOT NULL, created_at DATETIME(6) NOT NULL,
    published_by BIGINT NULL, published_at DATETIME(6) NULL, audience_fixed_at DATETIME(6) NULL, notice_id BIGINT NULL,
    KEY idx_campaign_due(state,audience_fixed_at,send_on),
    UNIQUE KEY uq_campaign_revision (kind,revision),
    UNIQUE KEY uq_campaign_notice (notice_id),
    CONSTRAINT fk_campaign_plan FOREIGN KEY (plan_id) REFERENCES subscriptions(id),
    CONSTRAINT fk_campaign_author FOREIGN KEY (created_by) REFERENCES users(id),
    CONSTRAINT fk_campaign_publisher FOREIGN KEY (published_by) REFERENCES users(id),
    CONSTRAINT fk_campaign_notice FOREIGN KEY (notice_id) REFERENCES notices(id) ON DELETE SET NULL,
    CONSTRAINT ck_campaign_plan CHECK ((audience='PLAN')=(plan_id IS NOT NULL)),
    CONSTRAINT ck_campaign_dates CHECK (send_on<=effective_on),
    CONSTRAINT ck_campaign_published CHECK ((state='PUBLISHED')=(published_by IS NOT NULL AND published_at IS NOT NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE campaign_recipients (
    id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    campaign_id BIGINT NOT NULL, user_id BIGINT NOT NULL,
    status ENUM('PENDING','CLAIMED','ACCEPTED','UNKNOWN','SUPPRESSED') NOT NULL,
    token_hash VARCHAR(64) NULL, updated_at DATETIME(6) NOT NULL,
    UNIQUE KEY uq_campaign_recipient(campaign_id,user_id),
    UNIQUE KEY uq_campaign_token(token_hash),
    KEY idx_campaign_recipient_pending(status,id),
    CONSTRAINT fk_campaign_recipient_event FOREIGN KEY(campaign_id) REFERENCES mail_campaigns(id),
    CONSTRAINT fk_campaign_recipient_user FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE marketing_choices (
    id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY, user_id BIGINT NOT NULL, allowed BIT NOT NULL,
    policy_version VARCHAR(100) COLLATE utf8mb4_bin NULL,
    source ENUM('PROFILE','EMAIL_LINK') NOT NULL, decided_at DATETIME(6) NOT NULL, expires_at DATETIME(6) NULL,
    KEY idx_marketing_history(user_id,id),
    CONSTRAINT fk_marketing_choice_user FOREIGN KEY(user_id) REFERENCES users(id),
    CONSTRAINT ck_marketing_choice_version CHECK (allowed=(policy_version IS NOT NULL)),
    CONSTRAINT ck_marketing_choice_link CHECK (source<>'EMAIL_LINK' OR allowed=0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
