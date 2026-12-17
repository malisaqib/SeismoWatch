-- T2 (FR-D02): log every change to a disaster's severity or status.
-- The app sets @app_user_id on its connection. It is NULL for anyone else.

DELIMITER //

CREATE TRIGGER trg_disaster_audit
AFTER UPDATE ON Disaster
FOR EACH ROW
BEGIN
    IF OLD.severity_level <> NEW.severity_level OR OLD.status <> NEW.status THEN
        INSERT INTO AuditLog (table_name, record_id, action_type, old_value, new_value, changed_by)
        VALUES (
            'Disaster',
            NEW.disaster_id,
            'UPDATE',
            JSON_OBJECT('severity_level', OLD.severity_level, 'status', OLD.status),
            JSON_OBJECT('severity_level', NEW.severity_level, 'status', NEW.status),
            @app_user_id
        );
    END IF;
END//

DELIMITER ;
