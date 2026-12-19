-- needs: ReliefProgram
-- Record a closeout date whenever a program is created or changed to Closed.
-- Covers FR-A08.

DELIMITER //

CREATE TRIGGER trg_relief_program_closeout_insert
BEFORE INSERT ON ReliefProgram
FOR EACH ROW
BEGIN
    IF NEW.status = 'Closed' THEN
        SET NEW.closeout_date = COALESCE(NEW.closeout_date, CURRENT_DATE);
    END IF;
END//

CREATE TRIGGER trg_relief_program_closeout_update
BEFORE UPDATE ON ReliefProgram
FOR EACH ROW
BEGIN
    IF NEW.status = 'Closed' THEN
        SET NEW.closeout_date = COALESCE(
            NEW.closeout_date,
            OLD.closeout_date,
            CURRENT_DATE
        );
    END IF;
END//

DELIMITER ;
