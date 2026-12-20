-- Register an approved organization for an active program.
-- Covers FR-D05 and FR-O03.

DELIMITER //

CREATE PROCEDURE RegisterOrganizationForProgram(
    IN p_org_id INT,
    IN p_program_id INT
)
BEGIN
    DECLARE v_org_count INT DEFAULT 0;
    DECLARE v_approval_status VARCHAR(20) DEFAULT NULL;
    DECLARE v_program_count INT DEFAULT 0;
    DECLARE v_program_status VARCHAR(20) DEFAULT NULL;
    DECLARE v_enrollment_count INT DEFAULT 0;

    SELECT COUNT(*), MAX(approval_status)
      INTO v_org_count, v_approval_status
      FROM Organization
     WHERE org_id = p_org_id;

    IF v_org_count = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Organization does not exist.';
    END IF;

    IF v_approval_status <> 'Approved' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Organization must be Approved to enroll.';
    END IF;

    SELECT COUNT(*), MAX(status)
      INTO v_program_count, v_program_status
      FROM ReliefProgram
     WHERE program_id = p_program_id;

    IF v_program_count = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Relief program does not exist.';
    END IF;

    IF v_program_status <> 'Active' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Relief program must be Active for enrollment.';
    END IF;

    SELECT COUNT(*)
      INTO v_enrollment_count
      FROM ProgramEnrollment
     WHERE org_id = p_org_id
       AND program_id = p_program_id;

    IF v_enrollment_count > 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Organization has already enrolled in this program.';
    END IF;

    INSERT INTO ProgramEnrollment (
        program_id,
        org_id,
        enrolled_date,
        enrollment_status
    )
    VALUES (
        p_program_id,
        p_org_id,
        CURRENT_DATE,
        'Active'
    );
END//

DELIMITER ;
