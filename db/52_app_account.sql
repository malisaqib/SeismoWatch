-- The account the app connects with. It can read everything, and add and edit
-- rows, with these limits so the database rules cannot be skipped:
--   * Nothing can be deleted. Records are closed, retired or withdrawn instead.
--   * Commitment and AidDistribution are written only through SP2, SP3 and
--     CancelCommitment.
--   * AuditLog is written only by triggers.
--   * Running totals, and the quantity of a logged delivery, cannot be edited.

DROP USER IF EXISTS '${MYSQL_USER}'@'%';
CREATE USER '${MYSQL_USER}'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}';
GRANT SELECT, EXECUTE ON ${MYSQL_DATABASE}.* TO '${MYSQL_USER}'@'%';

DELIMITER //

-- Loops over the tables that exist, so a new table needs no change here.
CREATE PROCEDURE GrantAppWrites()
BEGIN
    DECLARE finished BOOLEAN DEFAULT FALSE;
    DECLARE current_table VARCHAR(64);
    DECLARE insert_columns TEXT;
    DECLARE update_columns TEXT;
    DECLARE writable_tables CURSOR FOR
        SELECT TABLE_NAME
          FROM information_schema.TABLES
         WHERE TABLE_SCHEMA = DATABASE()
           AND TABLE_TYPE = 'BASE TABLE'
           AND TABLE_NAME NOT IN ('Commitment', 'AidDistribution', 'AuditLog');
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET finished = TRUE;

    SET SESSION group_concat_max_len = 10000;
    OPEN writable_tables;
    each_table: LOOP
        FETCH writable_tables INTO current_table;
        IF finished THEN
            LEAVE each_table;
        END IF;

        SELECT
            GROUP_CONCAT(IF(is_total, NULL, column_name_quoted)),
            GROUP_CONCAT(IF(is_total OR is_delivery_fact, NULL, column_name_quoted))
          INTO insert_columns, update_columns
          FROM (
            SELECT
                CONCAT('`', COLUMN_NAME, '`') AS column_name_quoted,
                TABLE_NAME = 'ResourceRequirement'
                    AND COLUMN_NAME IN ('quantity_committed', 'quantity_fulfilled', 'fulfillment_status')
                    AS is_total,
                TABLE_NAME = 'Fulfillment'
                    AND COLUMN_NAME IN ('commitment_id', 'quantity_delivered')
                    AS is_delivery_fact
              FROM information_schema.COLUMNS
             WHERE TABLE_SCHEMA = DATABASE()
               AND TABLE_NAME = current_table
          ) AS table_columns;

        SET @grant_sql = CONCAT(
            'GRANT INSERT (', insert_columns, '), UPDATE (', update_columns, ') ON `',
            DATABASE(), '`.`', current_table, '` TO ''${MYSQL_USER}''@''%'''
        );
        PREPARE grant_statement FROM @grant_sql;
        EXECUTE grant_statement;
        DEALLOCATE PREPARE grant_statement;
    END LOOP;
    CLOSE writable_tables;
END//

DELIMITER ;

CALL GrantAppWrites();
DROP PROCEDURE GrantAppWrites;
