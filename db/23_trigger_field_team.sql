-- needs: ReliefProgram, DisasterLocation, FieldTeam
-- T4 for field teams (FR-D04): a team's location must be in the same disaster
-- as the team's program. Musa's triggers do the same for ResourceRequirement.

DELIMITER //

CREATE TRIGGER trg_field_team_same_disaster_insert
BEFORE INSERT ON FieldTeam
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
            SET MESSAGE_TEXT = 'Field team location does not belong to the same disaster as the program.';
    END IF;
END//

CREATE TRIGGER trg_field_team_same_disaster_update
BEFORE UPDATE ON FieldTeam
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
            SET MESSAGE_TEXT = 'Field team location does not belong to the same disaster as the program.';
    END IF;
END//

DELIMITER ;
