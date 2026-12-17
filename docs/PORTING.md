# Moving the old code to MySQL

The old project (DisasterLink) uses PostgreSQL. SeismoWatch uses MySQL 8, so the old SQL will not run as it is. Treat it as a reference for structure and logic.

## Syntax changes

| Old (PostgreSQL) | New (MySQL 8) |
|---|---|
| `SERIAL PRIMARY KEY` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `CREATE TYPE x AS ENUM (...)` | Put `ENUM('A','B')` directly on the column |
| `col INT REFERENCES t(id)` | Write a separate `FOREIGN KEY (col) REFERENCES t(id)` line. MySQL 8.0 silently ignores the inline form. |
| `DEFAULT CURRENT_DATE` | `DEFAULT (CURRENT_DATE)`, with brackets |
| `TIMESTAMPTZ DEFAULT NOW()` | `DATETIME DEFAULT CURRENT_TIMESTAMP` |
| `COMMENT ON TABLE ...` | Remove it, or use `COMMENT '...'` inside CREATE TABLE |
| Trigger function plus `CREATE TRIGGER` | One `CREATE TRIGGER ... FOR EACH ROW BEGIN ... END`, between `DELIMITER //` lines |
| `RAISE EXCEPTION 'msg'` | `SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'msg'` |
| `IS DISTINCT FROM` | `NOT (a <=> b)` |
| `json_build_object(...)::TEXT` | `JSON_OBJECT(...)`, stored in a JSON column |
| `x::NUMERIC` | Not needed. Dividing integers with `/` gives a decimal. |
| Function that returns a table | Procedure that ends with a SELECT |
| Default value for a procedure argument | Not supported. Pass 70 from Python. |
| `INSERT ... RETURNING *` | Insert, then read `cursor.lastrowid` and SELECT the row |
| `SELECT setval(...)` | Remove it |
| `psycopg2` | `mysql-connector-python` |

Two useful facts, tested on MySQL 8.0.46:

- A BEFORE INSERT trigger on Fulfillment can lock the commitment with `SELECT ... FOR UPDATE` and add up the existing Fulfillment rows. T3 can work that way.
- `GRANT UPDATE (embedded_at) ON seismowatch.IncidentReport` really does block updates to every other column. FR-S04 can use it.

## Design changes

| Old design | New design |
|---|---|
| One `organization` table with empty columns for the subclasses, plus `org_category` | Organization, GovernmentUnit and NonGovernmentOrg. No `org_category`. |
| Admins are organizations | Admins are rows in SystemUser |
| `relief_camp` has its own `camp_id` | Key is (`location_id`, `camp_no`) |
| No stock table | OrgInventory |
| Same household, product, program and day blocked by UNIQUE | SP3 checks `redistribution_interval_days`. Do not copy the UNIQUE constraint. |
| Many foreign keys use CASCADE or SET NULL | RESTRICT, except camps and organization subclasses |
| CNIC stored with dashes | 13 digits, no dashes, can be NULL |
| Old SP2 is the gap report | The gap report is now **SP4**. The new SP2 is the pledge transaction, which has no old version. |

## Bugs in the old code

These were confirmed by running the old project. Do not copy them.

| Where | What goes wrong | Pack |
|---|---|---|
| Trigger T1 | It adds the pledge once per delivery. After two deliveries on a 1,200 pledge, `quantity_committed` shows 2,400. | 3 |
| Leaderboard view | Same mistake, so an organization that delivered 75% shows 37.5%. | 2 |
| Disaster impact view | Joining households, enrolments and aid in one query multiplies the sums. The 2022 flood shows 12,600,000 affected people instead of 1,050,000. Total each table separately, then join. | 1 |
| `GET /organizations/leaderboard` | Always returns error 422, because `/{org_id}` is declared above it. Put fixed paths first. | 2 |
| Recording aid or a report without a date | Fails. The code sends NULL, and a column default does not replace an explicit NULL. | 4, 5 |
| `DB_TYPE=mock` in the search code | Fails when started from the app. Change the import to `from search.mock_data import ...`. | 5 |
| Sample data | It sets `quantity_fulfilled` by hand and then inserts deliveries. The new T1 would count those twice. Start both totals at 0 and let SP2 and T1 fill them. | 3 |
