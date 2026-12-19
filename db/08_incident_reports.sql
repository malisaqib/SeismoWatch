-- needs: FieldTeam, SystemUser, DisasterLocation
-- Incident reports and re-indexing rule (FR-B05, FR-D10, FR-S01).

CREATE TABLE IncidentReport (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    team_id INT NOT NULL,
    location_id INT NOT NULL,
    submitted_by INT NOT NULL,
    report_title VARCHAR(200) NOT NULL,
    report_body TEXT NOT NULL,
    report_date DATETIME NOT NULL,
    severity_flag ENUM('Info', 'Warning', 'Critical') NOT NULL,
    team_status_reported ENUM('Operational', 'Needs Support', 'Suspended') NOT NULL,
    embedded_at DATETIME NULL,

    CONSTRAINT fk_report_team
        FOREIGN KEY (team_id) REFERENCES FieldTeam (team_id) ON DELETE RESTRICT,
    CONSTRAINT fk_report_location
        FOREIGN KEY (location_id) REFERENCES DisasterLocation (location_id) ON DELETE RESTRICT,
    CONSTRAINT fk_report_user
        FOREIGN KEY (submitted_by) REFERENCES SystemUser (user_id) ON DELETE RESTRICT,

    INDEX idx_report_team (team_id, report_date, report_id),
    INDEX idx_report_location (location_id),
    INDEX idx_report_user (submitted_by),
    INDEX idx_report_date (report_date),
    INDEX idx_report_severity (severity_flag),
    INDEX idx_report_embedded (embedded_at)
);

DELIMITER //

CREATE TRIGGER ResetIncidentEmbedding
BEFORE UPDATE ON IncidentReport
FOR EACH ROW
BEGIN
    IF NOT (BINARY OLD.report_title <=> BINARY NEW.report_title)
       OR NOT (BINARY OLD.report_body <=> BINARY NEW.report_body)
       OR NOT (OLD.team_id <=> NEW.team_id)
       OR NOT (OLD.location_id <=> NEW.location_id)
       OR NOT (OLD.report_date <=> NEW.report_date)
       OR NOT (OLD.severity_flag <=> NEW.severity_flag)
       OR NOT (OLD.team_status_reported <=> NEW.team_status_reported) THEN
        SET NEW.embedded_at = NULL;
    END IF;
END//

DELIMITER ;
