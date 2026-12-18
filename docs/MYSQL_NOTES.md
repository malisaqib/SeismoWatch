# MySQL notes

Things that are easy to get wrong in MySQL 8. All of these were tested on MySQL 8.0.

## Syntax

| Do this | Not this |
|---|---|
| Write each foreign key as its own line: `FOREIGN KEY (col) REFERENCES t(id)` | `col INT REFERENCES t(id)`. MySQL 8.0 accepts it and then ignores it. |
| `DEFAULT (CURRENT_DATE)`, with brackets | `DEFAULT CURRENT_DATE` gives a syntax error |
| `SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Clear message'` to reject something | Returning silently. The app shows the message to the user. |
| Put triggers and procedures between `DELIMITER //` and `DELIMITER ;` | Plain `;` ends the statement in the middle of the body |
| Pass every procedure argument, for example 70 for the gap threshold | Default values for arguments, which MySQL does not support |
| `NOT (a <=> b)` to compare values that may be NULL | `a <> b`, which is never true when one side is NULL |
| `JSON_OBJECT('field', value)` in a JSON column | Building JSON text by hand |

## Rules

- A BEFORE INSERT trigger can lock another table's row with `SELECT ... FOR UPDATE` and add up rows of its own table. T3 can work that way.
- A trigger cannot change the table it is defined on. Change other tables only.
- `GRANT UPDATE (embedded_at) ON seismowatch.IncidentReport` blocks updates to every other column. FR-S04 can use it.
- A CHECK constraint can only look at its own row. Rules across tables need a trigger or a procedure.
- Writing NULL into a column fails if it is NOT NULL, even when it has a default. Leave the column out, or set the value in your code.

## Common mistakes

| Mistake | What goes wrong | Instead |
|---|---|---|
| Joining commitments to deliveries, then adding up pledges | Each pledge is counted once per delivery. A 1,200 pledge with two deliveries shows as 2,400. | Total the deliveries per commitment in a subquery, then join |
| Joining several child tables in one query, then adding up | Rows repeat and every sum is multiplied | One subquery per total |
| A route `/{org_id}` above `/leaderboard` | `/leaderboard` is read as an ID and fails | Put fixed paths first |
| Reading `row[0]`, `row[1]` | Breaks when a column moves | Use `get_cursor()`, which returns rows by column name |
| Setting `quantity_fulfilled` by hand in sample data | T1 adds the deliveries on top, so they are counted twice | Start totals at 0 and let SP2 and T1 fill them |
| CNIC with dashes | Fails the 13-digit check | Store digits only |
