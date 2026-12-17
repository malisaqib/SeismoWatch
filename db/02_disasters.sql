-- Disasters, affected locations, relief camps and the audit log.
-- Covers FR-A03 to FR-A07 and FR-D10.

CREATE TABLE DisasterType (
    disaster_type_id  INT AUTO_INCREMENT PRIMARY KEY,
    type_name         VARCHAR(100) NOT NULL,
    description       TEXT,

    CONSTRAINT uq_disaster_type_name UNIQUE (type_name)
);

CREATE TABLE Disaster (
    disaster_id         INT AUTO_INCREMENT PRIMARY KEY,
    disaster_type_id    INT NOT NULL,
    disaster_name       VARCHAR(200) NOT NULL,
    severity_level      ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL,
    declaration_date    DATE NOT NULL,
    projected_end_date  DATE NOT NULL,
    actual_end_date     DATE NULL,
    status              ENUM('Active', 'Recovery', 'Closed') NOT NULL DEFAULT 'Active',
    description         TEXT,

    CONSTRAINT fk_disaster_type
        FOREIGN KEY (disaster_type_id) REFERENCES DisasterType (disaster_type_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_disaster_projected_end CHECK (projected_end_date >= declaration_date),
    CONSTRAINT chk_disaster_actual_end CHECK (actual_end_date >= declaration_date),

    INDEX idx_disaster_status (status),
    INDEX idx_disaster_severity (severity_level)
);

CREATE TABLE DisasterLocation (
    location_id          INT AUTO_INCREMENT PRIMARY KEY,
    disaster_id          INT NOT NULL,
    province             ENUM('Punjab', 'Sindh', 'KP', 'Balochistan', 'GB', 'AJK', 'ICT') NOT NULL,
    district             VARCHAR(100) NOT NULL,
    tehsil               VARCHAR(100) NOT NULL,
    affected_population  INT NOT NULL DEFAULT 0,
    latitude             DECIMAL(9, 6) NOT NULL,
    longitude            DECIMAL(9, 6) NOT NULL,
    location_status      ENUM('Active', 'Cleared') NOT NULL DEFAULT 'Active',

    CONSTRAINT fk_location_disaster
        FOREIGN KEY (disaster_id) REFERENCES Disaster (disaster_id)
        ON DELETE RESTRICT,
    CONSTRAINT uq_location_tehsil UNIQUE (disaster_id, district, tehsil),
    CONSTRAINT chk_location_population CHECK (affected_population >= 0),
    CONSTRAINT chk_location_latitude CHECK (latitude BETWEEN 23 AND 38),
    CONSTRAINT chk_location_longitude CHECK (longitude BETWEEN 60 AND 78),

    INDEX idx_location_area (province, district),
    INDEX idx_location_status (location_status)
);

-- Weak entity: camp 3 only means something inside its own location.
CREATE TABLE ReliefCamp (
    location_id  INT NOT NULL,
    camp_no      INT NOT NULL,
    camp_name    VARCHAR(200) NOT NULL,
    capacity     INT NOT NULL,
    camp_status  ENUM('Open', 'Full', 'Closed') NOT NULL DEFAULT 'Open',

    PRIMARY KEY (location_id, camp_no),
    CONSTRAINT fk_camp_location
        FOREIGN KEY (location_id) REFERENCES DisasterLocation (location_id)
        ON DELETE CASCADE,
    CONSTRAINT chk_camp_number CHECK (camp_no > 0),
    CONSTRAINT chk_camp_capacity CHECK (capacity > 0),

    INDEX idx_camp_status (camp_status)
);

-- Filled by triggers only. It has no foreign keys, so entries outlive the
-- records and users they describe.
CREATE TABLE AuditLog (
    log_id       INT AUTO_INCREMENT PRIMARY KEY,
    table_name   VARCHAR(64) NOT NULL,
    record_id    INT NOT NULL,
    action_type  ENUM('INSERT', 'UPDATE', 'DELETE') NOT NULL,
    old_value    JSON,
    new_value    JSON,
    changed_by   INT NULL,
    changed_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_audit_record (table_name, record_id),
    INDEX idx_audit_user (changed_by),
    INDEX idx_audit_time (changed_at)
);
