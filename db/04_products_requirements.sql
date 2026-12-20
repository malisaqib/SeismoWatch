-- needs: ReliefProgram, DisasterLocation
-- Product catalogue and program resource requirements, with indexes.
-- Covers FR-A03 (products), FR-A09 and FR-D10.

CREATE TABLE Product (
    product_id                   INT AUTO_INCREMENT PRIMARY KEY,
    product_name                 VARCHAR(200) NOT NULL,
    category                     ENUM(
        'Food', 'Medicine', 'Shelter', 'WASH', 'Non-Food Item', 'Equipment'
    ) NOT NULL,
    unit_of_measure              VARCHAR(50) NOT NULL,
    redistribution_interval_days INT NOT NULL DEFAULT 0,
    is_active                    BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT uq_product_name UNIQUE (product_name),
    CONSTRAINT chk_product_redistribution_interval
        CHECK (redistribution_interval_days >= 0),

    INDEX idx_product_category (category),
    INDEX idx_product_active (is_active)
);

-- fulfillment_pct is derived in views and procedures rather than stored.
CREATE TABLE ResourceRequirement (
    requirement_id      INT AUTO_INCREMENT PRIMARY KEY,
    program_id          INT NOT NULL,
    location_id         INT NOT NULL,
    product_id          INT NOT NULL,
    quantity_required   INT NOT NULL,
    quantity_committed  INT NOT NULL DEFAULT 0,
    quantity_fulfilled  INT NOT NULL DEFAULT 0,
    priority            ENUM('Low', 'Medium', 'High', 'Critical')
                        NOT NULL DEFAULT 'Medium',
    fulfillment_status  ENUM('Unfulfilled', 'Partially Fulfilled', 'Fulfilled')
                        NOT NULL DEFAULT 'Unfulfilled',
    needed_by_date      DATE NOT NULL,

    CONSTRAINT uq_requirement_program_location_product
        UNIQUE (program_id, location_id, product_id),
    CONSTRAINT fk_requirement_program
        FOREIGN KEY (program_id) REFERENCES ReliefProgram (program_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_requirement_location
        FOREIGN KEY (location_id) REFERENCES DisasterLocation (location_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_requirement_product
        FOREIGN KEY (product_id) REFERENCES Product (product_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_requirement_quantity_required
        CHECK (quantity_required > 0),
    CONSTRAINT chk_requirement_quantity_committed
        CHECK (quantity_committed >= 0),
    CONSTRAINT chk_requirement_quantity_fulfilled
        CHECK (quantity_fulfilled >= 0),

    INDEX idx_requirement_program (program_id),
    INDEX idx_requirement_location (location_id),
    INDEX idx_requirement_product (product_id),
    INDEX idx_requirement_status (fulfillment_status),
    INDEX idx_requirement_priority (priority),
    INDEX idx_requirement_needed_by (needed_by_date)
);
