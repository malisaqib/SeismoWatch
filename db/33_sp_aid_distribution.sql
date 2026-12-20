-- needs: Beneficiary, AidDistribution, Product, ReliefProgram
-- SP3 RecordAidDistribution (FR-D07, FR-B03): give aid to a household unless it
-- got the same product in the same program too recently.
-- Pass every argument. Use NULL for no team, and NULL for today's date.

DELIMITER //

CREATE PROCEDURE RecordAidDistribution(
    IN p_beneficiary_id INT,
    IN p_program_id INT,
    IN p_product_id INT,
    IN p_org_id INT,
    IN p_team_id INT,
    IN p_qty INT,
    IN p_distribution_date DATE,
    IN p_notes TEXT
)
BEGIN
    DECLARE v_not_found BOOLEAN DEFAULT FALSE;
    DECLARE v_household_id INT DEFAULT NULL;
    DECLARE v_program_id INT DEFAULT NULL;
    DECLARE v_interval_days INT DEFAULT 0;
    DECLARE v_date DATE DEFAULT NULL;
    DECLARE v_last_date DATE DEFAULT NULL;
    DECLARE v_distribution_id INT DEFAULT NULL;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_not_found = TRUE;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    IF p_qty IS NULL OR p_qty <= 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Distributed quantity must be greater than zero.';
    END IF;

    -- The column cannot be given NULL even with a default, so set the date here.
    SET v_date = COALESCE(p_distribution_date, CURRENT_DATE);

    START TRANSACTION;

    -- Step 1: lock the household so two officers cannot record the same item at once.
    SET v_not_found = FALSE;
    SELECT beneficiary_id
      INTO v_household_id
      FROM Beneficiary
     WHERE beneficiary_id = p_beneficiary_id
       FOR UPDATE;

    IF v_not_found THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Household does not exist.';
    END IF;

    SET v_not_found = FALSE;
    SELECT program_id
      INTO v_program_id
      FROM ReliefProgram
     WHERE program_id = p_program_id;

    IF v_not_found THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Relief program does not exist.';
    END IF;

    -- Step 2: how many days must pass before this product can be given again.
    SET v_not_found = FALSE;
    SELECT redistribution_interval_days
      INTO v_interval_days
      FROM Product
     WHERE product_id = p_product_id;

    IF v_not_found THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Product does not exist.';
    END IF;

    -- Step 3: the last time this household got this product in this program.
    SELECT MAX(distribution_date)
      INTO v_last_date
      FROM AidDistribution
     WHERE beneficiary_id = p_beneficiary_id
       AND program_id = p_program_id
       AND product_id = p_product_id;

    -- Step 4: too recent means reject, otherwise save it.
    IF v_last_date IS NOT NULL
       AND v_interval_days > 0
       AND ABS(DATEDIFF(v_date, v_last_date)) < v_interval_days THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'This household already received this product in this program within the redistribution interval.';
    END IF;

    INSERT INTO AidDistribution (
        beneficiary_id,
        program_id,
        product_id,
        org_id,
        team_id,
        quantity_distributed,
        distribution_date,
        notes
    )
    VALUES (
        p_beneficiary_id,
        p_program_id,
        p_product_id,
        p_org_id,
        p_team_id,
        p_qty,
        v_date,
        p_notes
    );

    SET v_distribution_id = LAST_INSERT_ID();

    COMMIT;

    SELECT v_distribution_id AS distribution_id;
END//

DELIMITER ;
