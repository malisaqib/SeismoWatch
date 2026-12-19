-- Organizations, their specializations and system users.
-- Covers FR-A01, FR-A02, FR-O01 and FR-D10.

CREATE TABLE Organization (
    org_id          INT AUTO_INCREMENT PRIMARY KEY,
    org_name        VARCHAR(200) NOT NULL,
    org_type        ENUM('Government', 'NGO') NOT NULL,
    contact_email   VARCHAR(254) NOT NULL,
    contact_phone   VARCHAR(30),
    head_office_city VARCHAR(100),
    approval_status ENUM('Pending', 'Approved', 'Rejected', 'Suspended')
                    NOT NULL DEFAULT 'Pending',
    approved_by     INT NULL,
    approval_date   DATETIME NULL,

    CONSTRAINT uq_organization_name UNIQUE (org_name),
    CONSTRAINT uq_organization_contact_email UNIQUE (contact_email),

    INDEX idx_organization_approval_status (approval_status),
    INDEX idx_organization_approved_by (approved_by)
);


CREATE TABLE SystemUser (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    org_id        INT NULL,
    full_name     VARCHAR(200) NOT NULL,
    email         VARCHAR(254) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('Admin', 'OrgCoordinator', 'FieldOfficer') NOT NULL,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_system_user_email UNIQUE (email),
    CONSTRAINT fk_system_user_organization
        FOREIGN KEY (org_id) REFERENCES Organization (org_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_system_user_organization
        CHECK (role = 'Admin' OR org_id IS NOT NULL),

    INDEX idx_system_user_org (org_id),
    INDEX idx_system_user_role (role),
    INDEX idx_system_user_active (is_active)
);

ALTER TABLE Organization
    ADD CONSTRAINT fk_organization_approved_by
        FOREIGN KEY (approved_by) REFERENCES SystemUser (user_id)
        ON DELETE RESTRICT;

CREATE TABLE GovernmentUnit (
    org_id            INT PRIMARY KEY,
    government_tier   ENUM('Federal', 'Provincial', 'District') NOT NULL,
    parent_authority  VARCHAR(200) NULL,

    CONSTRAINT fk_government_unit_organization
        FOREIGN KEY (org_id) REFERENCES Organization (org_id)
        ON DELETE CASCADE
);

CREATE TABLE NonGovernmentOrg (
    org_id                 INT PRIMARY KEY,
    registration_number    VARCHAR(100) NOT NULL,
    registration_authority VARCHAR(200) NOT NULL,
    is_international       BOOLEAN NOT NULL DEFAULT FALSE,
    focus_area             ENUM(
        'Medical', 'Food', 'Shelter', 'WASH', 'Logistics', 'Multi-sector'
    ) NOT NULL,

    CONSTRAINT uq_ngo_registration_number UNIQUE (registration_number),
    CONSTRAINT fk_ngo_organization
        FOREIGN KEY (org_id) REFERENCES Organization (org_id)
        ON DELETE CASCADE
);
