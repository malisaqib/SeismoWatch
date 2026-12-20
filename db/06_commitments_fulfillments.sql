-- needs: ResourceRequirement, Organization, SystemUser
-- Organization commitments (pledges) and deliveries (fulfillments), with indexes.
-- Covers FR-O05, FR-O07, FR-A10 and FR-D10.

CREATE TABLE Commitment (
    commitment_id           INT AUTO_INCREMENT PRIMARY KEY,
    requirement_id          INT NOT NULL,
    org_id                  INT NOT NULL,
    quantity_committed      INT NOT NULL,
    commitment_date         DATE NOT NULL DEFAULT (CURRENT_DATE),
    expected_delivery_date  DATE NOT NULL,
    commitment_status       ENUM('Active', 'Fulfilled', 'Cancelled')
                            NOT NULL DEFAULT 'Active',

    CONSTRAINT fk_commitment_requirement
        FOREIGN KEY (requirement_id) REFERENCES ResourceRequirement (requirement_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_commitment_organization
        FOREIGN KEY (org_id) REFERENCES Organization (org_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_commitment_quantity
        CHECK (quantity_committed > 0),
    CONSTRAINT chk_commitment_dates
        CHECK (expected_delivery_date >= commitment_date),

    INDEX idx_commitment_requirement (requirement_id),
    INDEX idx_commitment_org (org_id),
    INDEX idx_commitment_status (commitment_status),
    INDEX idx_commitment_date (commitment_date)
);

CREATE TABLE Fulfillment (
    fulfillment_id      INT AUTO_INCREMENT PRIMARY KEY,
    commitment_id       INT NOT NULL,
    verified_by         INT NULL,
    quantity_delivered  INT NOT NULL,
    delivery_date       DATE NOT NULL DEFAULT (CURRENT_DATE),
    delivery_method     ENUM('Direct', 'Via Warehouse', 'At Camp') NOT NULL,
    verified_at         DATETIME NULL,

    CONSTRAINT fk_fulfillment_commitment
        FOREIGN KEY (commitment_id) REFERENCES Commitment (commitment_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_fulfillment_verified_by
        FOREIGN KEY (verified_by) REFERENCES SystemUser (user_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_fulfillment_quantity
        CHECK (quantity_delivered > 0),

    INDEX idx_fulfillment_commitment (commitment_id),
    INDEX idx_fulfillment_verified_by (verified_by),
    INDEX idx_fulfillment_delivery_date (delivery_date)
);
