-- FR-S04: Restricted account for semantic search.
-- Read access to all tables.
-- Update access only to embedding timestamps.

DROP USER IF EXISTS '${SEARCH_MYSQL_USER}'@'%';

CREATE USER '${SEARCH_MYSQL_USER}'@'%'
IDENTIFIED BY '${SEARCH_MYSQL_PASSWORD}';

GRANT SELECT ON ${MYSQL_DATABASE}.*
TO '${SEARCH_MYSQL_USER}'@'%';

DELIMITER //

CREATE PROCEDURE GrantSearchWrites()
BEGIN
    DECLARE finished BOOLEAN DEFAULT FALSE;
    DECLARE current_table VARCHAR(64);

    DECLARE search_tables CURSOR FOR
        SELECT TABLE_NAME
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME IN ('IncidentReport', 'ReliefProgram')
          AND COLUMN_NAME = 'embedded_at';

    DECLARE CONTINUE HANDLER FOR NOT FOUND
        SET finished = TRUE;

    OPEN search_tables;

    each_table: LOOP
        FETCH search_tables INTO current_table;

        IF finished THEN
            LEAVE each_table;
        END IF;

        SET @grant_sql = CONCAT(
            'GRANT UPDATE (`embedded_at`) ON `',
            DATABASE(), '`.`', current_table,
            '` TO ''${SEARCH_MYSQL_USER}''@''%'''
        );

        PREPARE grant_statement FROM @grant_sql;
        EXECUTE grant_statement;
        DEALLOCATE PREPARE grant_statement;
    END LOOP;

    CLOSE search_tables;
END//

DELIMITER ;

CALL GrantSearchWrites();

DROP PROCEDURE GrantSearchWrites;
