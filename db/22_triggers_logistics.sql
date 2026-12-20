-- needs: ReliefProgram, DisasterLocation, ResourceRequirement, Commitment, Fulfillment
-- Logistics triggers:
--   T4 (FR-D04): keep each requirement's location inside its program's disaster.
--   T3 (FR-D03): block over-delivery and deliveries on cancelled commitments.
--   T1 (FR-D01): update quantity_fulfilled, fulfillment_status and commitment_status.

DELIMITER //

CREATE TRIGGER trg_requirement_same_disaster_insert
BEFORE INSERT ON ResourceRequirement
FOR EACH ROW
BEGIN
    DECLARE v_program_disaster INT DEFAULT NULL;
    DECLARE v_location_disaster INT DEFAULT NULL;

    SELECT disaster_id
      INTO v_program_disaster
      FROM ReliefProgram
     WHERE program_id = NEW.program_id;

    SELECT disaster_id
      INTO v_location_disaster
      FROM DisasterLocation
     WHERE location_id = NEW.location_id;

    IF v_program_disaster IS NOT NULL
       AND v_location_disaster IS NOT NULL
       AND v_program_disaster <> v_location_disaster THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Location does not belong to the same disaster as the program.';
    END IF;
END//

CREATE TRIGGER trg_requirement_same_disaster_update
BEFORE UPDATE ON ResourceRequirement
FOR EACH ROW
BEGIN
    DECLARE v_program_disaster INT DEFAULT NULL;
    DECLARE v_location_disaster INT DEFAULT NULL;

    SELECT disaster_id
      INTO v_program_disaster
      FROM ReliefProgram
     WHERE program_id = NEW.program_id;

    SELECT disaster_id
      INTO v_location_disaster
      FROM DisasterLocation
     WHERE location_id = NEW.location_id;

    IF v_program_disaster IS NOT NULL
       AND v_location_disaster IS NOT NULL
       AND v_program_disaster <> v_location_disaster THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Location does not belong to the same disaster as the program.';
    END IF;
END//

CREATE TRIGGER trg_fulfillment_before_insert
BEFORE INSERT ON Fulfillment
FOR EACH ROW
BEGIN
    DECLARE v_committed INT DEFAULT NULL;
    DECLARE v_status VARCHAR(20) DEFAULT NULL;
    DECLARE v_already_delivered INT DEFAULT 0;

    SELECT quantity_committed, commitment_status
      INTO v_committed, v_status
      FROM Commitment
     WHERE commitment_id = NEW.commitment_id
       FOR UPDATE;

    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Commitment does not exist.';
    END IF;

    IF v_status = 'Cancelled' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Cannot log a delivery against a cancelled commitment.';
    END IF;

    IF NEW.quantity_delivered IS NULL OR NEW.quantity_delivered <= 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Delivered quantity must be greater than zero.';
    END IF;

    SELECT COALESCE(SUM(quantity_delivered), 0)
      INTO v_already_delivered
      FROM Fulfillment
     WHERE commitment_id = NEW.commitment_id;

    IF v_already_delivered + NEW.quantity_delivered > v_committed THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Total delivered quantity cannot exceed the committed quantity.';
    END IF;
END//

-- T1 only adds the new delivery to quantity_fulfilled; it never touches quantity_committed.
CREATE TRIGGER trg_fulfillment_after_insert
AFTER INSERT ON Fulfillment
FOR EACH ROW
BEGIN
    DECLARE v_requirement_id INT DEFAULT NULL;
    DECLARE v_committed INT DEFAULT 0;
    DECLARE v_required INT DEFAULT 0;
    DECLARE v_current_fulfilled INT DEFAULT 0;
    DECLARE v_new_fulfilled INT DEFAULT 0;
    DECLARE v_new_status VARCHAR(30) DEFAULT 'Unfulfilled';
    DECLARE v_total_delivered INT DEFAULT 0;

    SELECT requirement_id, quantity_committed
      INTO v_requirement_id, v_committed
      FROM Commitment
     WHERE commitment_id = NEW.commitment_id;

    SELECT quantity_required, quantity_fulfilled
      INTO v_required, v_current_fulfilled
      FROM ResourceRequirement
     WHERE requirement_id = v_requirement_id
       FOR UPDATE;

    SET v_new_fulfilled = v_current_fulfilled + NEW.quantity_delivered;

    IF v_new_fulfilled <= 0 THEN
        SET v_new_status = 'Unfulfilled';
    ELSEIF v_new_fulfilled >= v_required THEN
        SET v_new_status = 'Fulfilled';
    ELSE
        SET v_new_status = 'Partially Fulfilled';
    END IF;

    UPDATE ResourceRequirement
       SET quantity_fulfilled = v_new_fulfilled,
           fulfillment_status = v_new_status
     WHERE requirement_id = v_requirement_id;

    SELECT COALESCE(SUM(quantity_delivered), 0)
      INTO v_total_delivered
      FROM Fulfillment
     WHERE commitment_id = NEW.commitment_id;

    IF v_total_delivered >= v_committed THEN
        UPDATE Commitment
           SET commitment_status = 'Fulfilled'
         WHERE commitment_id = NEW.commitment_id;
    END IF;
END//

DELIMITER ;
