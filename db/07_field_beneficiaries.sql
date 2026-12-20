-- needs: ReliefProgram, Organization, SystemUser, Product
-- Field teams, beneficiary households and aid distributions.
-- Covers FR-O08, FR-B01 to FR-B03 and FR-D10.
-- Foreign keys point at DisasterLocation, ReliefCamp, Organization,
-- ReliefProgram and Product, which belong to other packs.

-- A team an organization sends to one location under one program.
-- The rule that the location must belong to the program's disaster is
-- trigger T4, in 23_trigger_field_team.sql.
CREATE TABLE FieldTeam (
    team_id          INT AUTO_INCREMENT PRIMARY KEY,
    org_id           INT NOT NULL,
    program_id       INT NOT NULL,
    location_id      INT NOT NULL,
    team_name        VARCHAR(200) NOT NULL,
    leader_name      VARCHAR(200) NOT NULL,
    leader_phone     VARCHAR(20) NOT NULL,
    headcount        INT NOT NULL,
    deployment_date  DATE NOT NULL DEFAULT (CURRENT_DATE),
    withdrawal_date  DATE NULL,
    team_status      ENUM('Active', 'Withdrawn') NOT NULL DEFAULT 'Active',

    CONSTRAINT fk_team_org
        FOREIGN KEY (org_id) REFERENCES Organization (org_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_team_program
        FOREIGN KEY (program_id) REFERENCES ReliefProgram (program_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_team_location
        FOREIGN KEY (location_id) REFERENCES DisasterLocation (location_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_team_headcount CHECK (headcount > 0),
    CONSTRAINT chk_team_withdrawal CHECK (withdrawal_date >= deployment_date),

    -- MySQL already indexes the three foreign keys above.
    INDEX idx_team_status (team_status)
);

-- One row is one household, identified by the CNIC of its head when known.
-- Several households may have no CNIC (NULL). Two may never share one.
CREATE TABLE Beneficiary (
    beneficiary_id      INT AUTO_INCREMENT PRIMARY KEY,
    head_cnic           CHAR(13) NULL,
    location_id         INT NOT NULL,
    camp_no             INT NULL,
    head_name           VARCHAR(200) NOT NULL,
    contact_number      VARCHAR(20) NOT NULL,
    family_size         INT NOT NULL,
    vulnerable_members  INT NOT NULL DEFAULT 0,
    origin_village      VARCHAR(100) NOT NULL,
    origin_tehsil       VARCHAR(100) NOT NULL,
    origin_district     VARCHAR(100) NOT NULL,
    displacement_status ENUM('Displaced', 'Sheltering in place', 'Returned') NOT NULL,
    registration_date   DATE NOT NULL DEFAULT (CURRENT_DATE),

    CONSTRAINT uq_beneficiary_cnic UNIQUE (head_cnic),
    CONSTRAINT fk_beneficiary_location
        FOREIGN KEY (location_id) REFERENCES DisasterLocation (location_id)
        ON DELETE RESTRICT,
    -- Both columns together, so a camp must belong to the household's own
    -- location. It is not checked while camp_no is NULL (no camp).
    CONSTRAINT fk_beneficiary_camp
        FOREIGN KEY (location_id, camp_no) REFERENCES ReliefCamp (location_id, camp_no)
        ON DELETE RESTRICT,
    CONSTRAINT chk_beneficiary_cnic CHECK (head_cnic REGEXP '^[0-9]{13}$'),
    CONSTRAINT chk_beneficiary_family CHECK (family_size > 0),
    CONSTRAINT chk_beneficiary_vulnerable CHECK (vulnerable_members >= 0),

    INDEX idx_beneficiary_status (displacement_status),
    INDEX idx_beneficiary_registered (registration_date)
);

-- One row each time a household is given a product.
-- There is deliberately no UNIQUE (beneficiary, product, program): repeat aid
-- is allowed once the product's interval has passed. Procedure SP3
-- (33_sp_aid_distribution.sql) checks the interval.
CREATE TABLE AidDistribution (
    distribution_id     INT AUTO_INCREMENT PRIMARY KEY,
    beneficiary_id      INT NOT NULL,
    program_id          INT NOT NULL,
    product_id          INT NOT NULL,
    org_id              INT NOT NULL,
    team_id             INT NULL,
    quantity_distributed INT NOT NULL,
    distribution_date   DATE NOT NULL DEFAULT (CURRENT_DATE),
    notes               TEXT,

    CONSTRAINT fk_aid_beneficiary
        FOREIGN KEY (beneficiary_id) REFERENCES Beneficiary (beneficiary_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_aid_program
        FOREIGN KEY (program_id) REFERENCES ReliefProgram (program_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_aid_product
        FOREIGN KEY (product_id) REFERENCES Product (product_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_aid_org
        FOREIGN KEY (org_id) REFERENCES Organization (org_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_aid_team
        FOREIGN KEY (team_id) REFERENCES FieldTeam (team_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_aid_quantity CHECK (quantity_distributed > 0),

    -- SP3 looks up the last time this household got this product in this program.
    INDEX idx_aid_repeat_check (beneficiary_id, product_id, program_id, distribution_date),
    INDEX idx_aid_date (distribution_date)
);
