-- Relief programs and organization enrollment.
-- Covers FR-A08, FR-O03 and FR-D10.

CREATE TABLE ReliefProgram (
    program_id     INT AUTO_INCREMENT PRIMARY KEY,
    disaster_id    INT NOT NULL,
    created_by     INT NOT NULL,
    program_name   VARCHAR(200) NOT NULL,
    objectives     TEXT,
    summary        TEXT,
    start_date     DATE NOT NULL,
    end_date       DATE NOT NULL,
    closeout_date  DATE NULL,
    status         ENUM('Planning', 'Active', 'Closed')
                   NOT NULL DEFAULT 'Planning',
    embedded_at    DATETIME NULL,

    CONSTRAINT fk_relief_program_disaster
        FOREIGN KEY (disaster_id) REFERENCES Disaster (disaster_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_relief_program_creator
        FOREIGN KEY (created_by) REFERENCES SystemUser (user_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_relief_program_dates CHECK (end_date >= start_date),

    INDEX idx_relief_program_disaster (disaster_id),
    INDEX idx_relief_program_creator (created_by),
    INDEX idx_relief_program_status (status)
);


CREATE TABLE ProgramEnrollment (
    enrollment_id     INT AUTO_INCREMENT PRIMARY KEY,
    program_id        INT NOT NULL,
    org_id            INT NOT NULL,
    enrolled_date     DATE NOT NULL,
    enrollment_status ENUM('Active', 'Withdrawn')
                      NOT NULL DEFAULT 'Active',

    CONSTRAINT uq_program_enrollment UNIQUE (program_id, org_id),
    CONSTRAINT fk_program_enrollment_program
        FOREIGN KEY (program_id) REFERENCES ReliefProgram (program_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_program_enrollment_organization
        FOREIGN KEY (org_id) REFERENCES Organization (org_id)
        ON DELETE RESTRICT,

    INDEX idx_program_enrollment_org (org_id),
    INDEX idx_program_enrollment_status (enrollment_status)
);
