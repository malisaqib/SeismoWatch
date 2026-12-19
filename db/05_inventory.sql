-- needs: Product
-- Organization stock by catalogue product.
-- Covers FR-O02 and FR-D10.

CREATE TABLE OrgInventory (
    org_id            INT NOT NULL,
    product_id        INT NOT NULL,
    quantity_available INT NOT NULL DEFAULT 0,
    last_updated      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                      ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (org_id, product_id),
    CONSTRAINT fk_org_inventory_organization
        FOREIGN KEY (org_id) REFERENCES Organization (org_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_org_inventory_product
        FOREIGN KEY (product_id) REFERENCES Product (product_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_org_inventory_quantity CHECK (quantity_available >= 0),

    INDEX idx_org_inventory_product (product_id)
);
