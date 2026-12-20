-- needs: Organization, GovernmentUnit, NonGovernmentOrg
-- An organization has exactly one subclass row, and it must match org_type:
-- Government -> GovernmentUnit, NGO -> NonGovernmentOrg.
-- A foreign key cannot check this, so these triggers do. The API inserts the
-- Organization row and its subclass row in one transaction.

DELIMITER //

CREATE TRIGGER trg_government_unit_matches_type
BEFORE INSERT ON GovernmentUnit
FOR EACH ROW
BEGIN
    IF (SELECT org_type FROM Organization WHERE org_id = NEW.org_id) <> 'Government' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Only a Government organization can have government unit details.';
    END IF;
    IF EXISTS (SELECT 1 FROM NonGovernmentOrg WHERE org_id = NEW.org_id) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'This organization already has NGO details.';
    END IF;
END//

CREATE TRIGGER trg_ngo_matches_type
BEFORE INSERT ON NonGovernmentOrg
FOR EACH ROW
BEGIN
    IF (SELECT org_type FROM Organization WHERE org_id = NEW.org_id) <> 'NGO' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Only an NGO can have NGO details.';
    END IF;
    IF EXISTS (SELECT 1 FROM GovernmentUnit WHERE org_id = NEW.org_id) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'This organization already has government unit details.';
    END IF;
END//

-- Changing an organization's type would leave its subclass row on the wrong side.
CREATE TRIGGER trg_organization_type_fixed
BEFORE UPDATE ON Organization
FOR EACH ROW
BEGIN
    IF NEW.org_type <> OLD.org_type THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'An organization''s type cannot be changed after registration.';
    END IF;
END//

DELIMITER ;
