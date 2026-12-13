-- B2 only. Seed a singleton in the same guarded migration, never during application startup.
CREATE TABLE b2_trial_control (
    id BIGINT NOT NULL PRIMARY KEY,
    closed_at DATETIME(6) NULL,
    erasure_head CHAR(64) NOT NULL DEFAULT '0000000000000000000000000000000000000000000000000000000000000000',
    CONSTRAINT ck_b2_trial_singleton CHECK (id = 1)
);
INSERT INTO b2_trial_control (id, closed_at) VALUES (1, NULL);

CREATE TABLE b2_trial_members (
    user_id BIGINT NOT NULL PRIMARY KEY,
    trial_key CHAR(36) NOT NULL UNIQUE,
    source VARCHAR(16) NOT NULL,
    closing_at DATETIME(6) NULL,
    pilot_grant_id BIGINT NULL UNIQUE,
    pilot_plan_id BIGINT NULL,
    pilot_started_at DATE NULL,
    pilot_expires_at DATE NULL,
    pilot_quota INT NULL,
    accepted_at DATETIME(6) NULL,
    terms_version VARCHAR(100) NULL,
    privacy_version VARCHAR(100) NULL,
    CONSTRAINT fk_b2_trial_member FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT ck_b2_trial_origin CHECK (
        (source = 'SIGNUP' AND pilot_grant_id IS NULL AND pilot_plan_id IS NULL AND
         pilot_started_at IS NULL AND pilot_expires_at IS NULL AND pilot_quota IS NULL)
        OR
        (source = 'PILOT' AND pilot_grant_id IS NOT NULL AND pilot_plan_id IS NOT NULL AND
         pilot_started_at IS NOT NULL AND pilot_expires_at IS NOT NULL AND pilot_quota IS NOT NULL AND
         pilot_quota > 0 AND pilot_expires_at >= pilot_started_at)
    ),
    CONSTRAINT ck_b2_trial_declaration CHECK (
        (accepted_at IS NULL AND terms_version IS NULL AND privacy_version IS NULL) OR
        (accepted_at IS NOT NULL AND terms_version IS NOT NULL AND privacy_version IS NOT NULL)
    )
);

CREATE TABLE b2_trial_file_cleanup (
    storage_root VARCHAR(10) NOT NULL,
    file_key VARCHAR(500) /*!80000 CHARACTER SET utf8mb4 COLLATE utf8mb4_bin */ NOT NULL,
    PRIMARY KEY (storage_root, file_key)
);
