-- needs: Disaster, DisasterLocation, ReliefProgram, ProgramEnrollment, Product, OrgInventory, ResourceRequirement, Commitment, Fulfillment
-- Stored procedures for pledges, cancellations and gap reporting.
-- Covers FR-D06 (SP2), FR-O06 (CancelCommitment) and FR-D08 / FR-R02 (SP4).

DELIMITER //

-- SP2: pledge stock to a requirement in one atomic transaction.
-- Lock order is always ResourceRequirement, then OrgInventory (shared with CancelCommitment).
CREATE PROCEDURE CommitToRequirement(
    IN p_org_id INT,
    IN p_requirement_id INT,
    IN p_qty INT,
    IN p_expected_delivery_date DATE
)
BEGIN
    DECLARE v_not_found BOOLEAN DEFAULT FALSE;
    DECLARE v_stock_missing BOOLEAN DEFAULT FALSE;
    DECLARE v_program_id INT DEFAULT NULL;
    DECLARE v_product_id INT DEFAULT NULL;
    DECLARE v_qty_required INT DEFAULT 0;
    DECLARE v_qty_committed INT DEFAULT 0;
    DECLARE v_needed_by_date DATE DEFAULT NULL;
    DECLARE v_stock INT DEFAULT 0;
    DECLARE v_program_status VARCHAR(20) DEFAULT NULL;
    DECLARE v_enrollment_status VARCHAR(20) DEFAULT NULL;
    DECLARE v_expected_date DATE DEFAULT NULL;
    DECLARE v_commitment_id INT DEFAULT NULL;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_not_found = TRUE;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    IF p_qty IS NULL OR p_qty <= 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Committed quantity must be greater than zero.';
    END IF;

    START TRANSACTION;

    -- Lock 1: requirement row.
    SET v_not_found = FALSE;
    SELECT program_id, product_id, quantity_required, quantity_committed, needed_by_date
      INTO v_program_id, v_product_id, v_qty_required, v_qty_committed, v_needed_by_date
      FROM ResourceRequirement
     WHERE requirement_id = p_requirement_id
       FOR UPDATE;

    IF v_not_found THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Resource requirement does not exist.';
    END IF;

    -- Lock 2: organization stock row for the same product.
    SET v_not_found = FALSE;
    SELECT quantity_available
      INTO v_stock
      FROM OrgInventory
     WHERE org_id = p_org_id
       AND product_id = v_product_id
       FOR UPDATE;
    SET v_stock_missing = v_not_found;

    SET v_not_found = FALSE;
    SELECT status
      INTO v_program_status
      FROM ReliefProgram
     WHERE program_id = v_program_id;

    IF v_not_found OR v_program_status <> 'Active' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Commitments can only be made to Active relief programs.';
    END IF;

    SET v_not_found = FALSE;
    SELECT enrollment_status
      INTO v_enrollment_status
      FROM ProgramEnrollment
     WHERE program_id = v_program_id
       AND org_id = p_org_id;

    IF v_not_found OR v_enrollment_status <> 'Active' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Organization must be actively enrolled in this program to commit.';
    END IF;

    IF v_stock_missing OR v_stock < p_qty THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Insufficient organization inventory for this commitment.';
    END IF;

    IF v_qty_committed + p_qty > v_qty_required THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Commitment exceeds the remaining required quantity.';
    END IF;

    SET v_expected_date = COALESCE(
        p_expected_delivery_date,
        GREATEST(v_needed_by_date, CURRENT_DATE)
    );

    IF v_expected_date < CURRENT_DATE THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Expected delivery date cannot be before today.';
    END IF;

    INSERT INTO Commitment (
        requirement_id,
        org_id,
        quantity_committed,
        commitment_date,
        expected_delivery_date,
        commitment_status
    )
    VALUES (
        p_requirement_id,
        p_org_id,
        p_qty,
        CURRENT_DATE,
        v_expected_date,
        'Active'
    );

    SET v_commitment_id = LAST_INSERT_ID();

    UPDATE OrgInventory
       SET quantity_available = quantity_available - p_qty,
           last_updated = CURRENT_TIMESTAMP
     WHERE org_id = p_org_id
       AND product_id = v_product_id;

    UPDATE ResourceRequirement
       SET quantity_committed = quantity_committed + p_qty
     WHERE requirement_id = p_requirement_id;

    COMMIT;

    SELECT v_commitment_id AS commitment_id;
END//

-- FR-O06: cancel an active commitment and return only the undelivered portion.
CREATE PROCEDURE CancelCommitment(
    IN p_commitment_id INT
)
BEGIN
    DECLARE v_not_found BOOLEAN DEFAULT FALSE;
    DECLARE v_stock_missing BOOLEAN DEFAULT FALSE;
    DECLARE v_requirement_id INT DEFAULT NULL;
    DECLARE v_org_id INT DEFAULT NULL;
    DECLARE v_product_id INT DEFAULT NULL;
    DECLARE v_stock INT DEFAULT 0;
    DECLARE v_committed INT DEFAULT 0;
    DECLARE v_status VARCHAR(20) DEFAULT NULL;
    DECLARE v_delivered INT DEFAULT 0;
    DECLARE v_undelivered INT DEFAULT 0;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_not_found = TRUE;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    SET v_not_found = FALSE;
    SELECT requirement_id, org_id
      INTO v_requirement_id, v_org_id
      FROM Commitment
     WHERE commitment_id = p_commitment_id;

    IF v_not_found THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Commitment does not exist.';
    END IF;

    -- Lock 1: requirement row (same order as CommitToRequirement).
    SET v_not_found = FALSE;
    SELECT product_id
      INTO v_product_id
      FROM ResourceRequirement
     WHERE requirement_id = v_requirement_id
       FOR UPDATE;

    -- Lock 2: organization stock row.
    SET v_not_found = FALSE;
    SELECT quantity_available
      INTO v_stock
      FROM OrgInventory
     WHERE org_id = v_org_id
       AND product_id = v_product_id
       FOR UPDATE;
    SET v_stock_missing = v_not_found;

    -- Lock 3: commitment row.
    SET v_not_found = FALSE;
    SELECT quantity_committed, commitment_status
      INTO v_committed, v_status
      FROM Commitment
     WHERE commitment_id = p_commitment_id
       FOR UPDATE;

    IF v_status = 'Cancelled' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Commitment is already cancelled.';
    END IF;

    IF v_status = 'Fulfilled' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A fulfilled commitment cannot be cancelled.';
    END IF;

    SELECT COALESCE(SUM(quantity_delivered), 0)
      INTO v_delivered
      FROM Fulfillment
     WHERE commitment_id = p_commitment_id;

    SET v_undelivered = v_committed - v_delivered;

    IF v_undelivered <= 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Commitment has already been fully delivered.';
    END IF;

    UPDATE Commitment
       SET commitment_status = 'Cancelled'
     WHERE commitment_id = p_commitment_id;

    UPDATE ResourceRequirement
       SET quantity_committed = quantity_committed - v_undelivered
     WHERE requirement_id = v_requirement_id;

    IF v_stock_missing THEN
        INSERT INTO OrgInventory (org_id, product_id, quantity_available, last_updated)
        VALUES (v_org_id, v_product_id, v_undelivered, CURRENT_TIMESTAMP);
    ELSE
        UPDATE OrgInventory
           SET quantity_available = quantity_available + v_undelivered,
               last_updated = CURRENT_TIMESTAMP
         WHERE org_id = v_org_id
           AND product_id = v_product_id;
    END IF;

    COMMIT;

    SELECT
        p_commitment_id AS commitment_id,
        v_delivered AS quantity_delivered,
        v_undelivered AS quantity_returned;
END//

-- SP4: requirements in active programs whose fulfillment % is below threshold.
-- Queries base tables directly so this file does not depend on view creation order.
CREATE PROCEDURE GenerateRequirementGapReport(
    IN p_program_id INT,
    IN p_threshold_pct DECIMAL(5, 2)
)
BEGIN
    IF p_threshold_pct IS NULL OR p_threshold_pct < 0 OR p_threshold_pct > 100 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Threshold percentage must be between 0 and 100.';
    END IF;

    SELECT
        rr.requirement_id,
        rr.program_id,
        rp.program_name,
        rp.status AS program_status,
        rp.disaster_id,
        d.disaster_name,
        rr.location_id,
        dl.province,
        dl.district,
        dl.tehsil,
        rr.product_id,
        p.product_name,
        p.category,
        p.unit_of_measure,
        rr.priority,
        rr.fulfillment_status,
        rr.needed_by_date,
        rr.quantity_required,
        rr.quantity_committed,
        rr.quantity_fulfilled,
        GREATEST(rr.quantity_required - rr.quantity_fulfilled, 0) AS unmet_quantity,
        GREATEST(rr.quantity_required - rr.quantity_committed, 0) AS uncommitted_quantity,
        CASE
            WHEN rr.quantity_required = 0 THEN 0.00
            ELSE ROUND(100.0 * rr.quantity_fulfilled / rr.quantity_required, 2)
        END AS fulfillment_pct
    FROM ResourceRequirement rr
    JOIN ReliefProgram rp ON rp.program_id = rr.program_id
    JOIN Disaster d ON d.disaster_id = rp.disaster_id
    JOIN DisasterLocation dl ON dl.location_id = rr.location_id
    JOIN Product p ON p.product_id = rr.product_id
    WHERE rp.status = 'Active'
      AND (p_program_id IS NULL OR rr.program_id = p_program_id)
      AND (
          CASE
              WHEN rr.quantity_required = 0 THEN 0.00
              ELSE ROUND(100.0 * rr.quantity_fulfilled / rr.quantity_required, 2)
          END
      ) < p_threshold_pct
    ORDER BY
        unmet_quantity DESC,
        FIELD(rr.priority, 'Critical', 'High', 'Medium', 'Low'),
        rr.needed_by_date ASC,
        rr.requirement_id ASC;
END//

DELIMITER ;
