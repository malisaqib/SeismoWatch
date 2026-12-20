# 3. Schema, rules, indexes and transactions

The whole database is built from the numbered SQL files in [`db/`](../db). `python db/build.py` runs them in number order on a fresh database.

| Files | Contents |
|---|---|
| `01` to `08` | Tables (DDL), with keys, foreign keys, CHECK constraints and indexes |
| `21` to `24` | Triggers |
| `31` to `33` | Stored procedures |
| `41` to `44` | Views |
| `51`, `52` | Database accounts for the search pipeline and the app |
| `61` to `69` | Sample data |

**In total:** 20 tables, 33 foreign keys, 23 CHECK constraints, 64 secondary indexes, 13 triggers, 5 stored procedures and 6 views.

## Tables

| File | Tables |
|---|---|
| [01_organizations_users.sql](../db/01_organizations_users.sql) | Organization, SystemUser, GovernmentUnit, NonGovernmentOrg |
| [02_disasters.sql](../db/02_disasters.sql) | DisasterType, Disaster, DisasterLocation, ReliefCamp, AuditLog |
| [03_programs.sql](../db/03_programs.sql) | ReliefProgram, ProgramEnrollment |
| [04_products_requirements.sql](../db/04_products_requirements.sql) | Product, ResourceRequirement |
| [05_inventory.sql](../db/05_inventory.sql) | OrgInventory |
| [06_commitments_fulfillments.sql](../db/06_commitments_fulfillments.sql) | Commitment, Fulfillment |
| [07_field_beneficiaries.sql](../db/07_field_beneficiaries.sql) | FieldTeam, Beneficiary, AidDistribution |
| [08_incident_reports.sql](../db/08_incident_reports.sql) | IncidentReport |

Foreign keys use `ON DELETE RESTRICT`, so a record that others refer to can't be deleted. There are two exceptions: a camp is deleted with its location, and a subclass row with its organization (`ON DELETE CASCADE`).

### CHECK constraints

| Table | Rule |
|---|---|
| Disaster | projected and actual end dates are not before the declaration date |
| DisasterLocation | latitude between 23 and 38, longitude between 60 and 78 (inside Pakistan); affected population ≥ 0 |
| ReliefCamp | camp number > 0, capacity > 0 |
| SystemUser | `role = 'Admin' OR org_id IS NOT NULL`: everyone except an admin belongs to an organization |
| ReliefProgram | end date not before start date |
| Product | redistribution interval ≥ 0 days |
| ResourceRequirement | quantity required > 0; committed and fulfilled ≥ 0 |
| OrgInventory | stock ≥ 0 |
| Commitment | quantity > 0; expected delivery not before the pledge date |
| Fulfillment | quantity delivered > 0 |
| FieldTeam | headcount > 0; withdrawal not before deployment |
| Beneficiary | CNIC is 13 digits; family size > 0; vulnerable members ≥ 0 |
| AidDistribution | quantity > 0 |

## Triggers

| Code | Trigger | Table, timing | What it does |
|---|---|---|---|
| T1 | `trg_fulfillment_after_insert` | Fulfillment, after insert | Adds the delivery to the requirement's `quantity_fulfilled`, sets `fulfillment_status`, and marks the pledge Fulfilled once it is fully delivered |
| T2 | `trg_disaster_audit` | Disaster, after update | Writes the old and new severity and status, and the user (`@app_user_id`), to AuditLog |
| T3 | `trg_fulfillment_before_insert` | Fulfillment, before insert | Refuses a delivery on a cancelled pledge, or one that would take the total delivered past the pledged quantity. Locks the pledge row first. |
| T4 | `trg_requirement_same_disaster_insert`, `_update` | ResourceRequirement, before insert and update | A need's place must belong to the same disaster as its program |
| T4 | `trg_field_team_same_disaster_insert`, `_update` | FieldTeam, before insert and update | A team's place must belong to the same disaster as its program |
| | `trg_relief_program_closeout_insert`, `_update` | ReliefProgram, before insert and update | Records a closeout date when a program becomes Closed |
| | `trg_government_unit_matches_type`, `trg_ngo_matches_type` | GovernmentUnit, NonGovernmentOrg, before insert | The subclass must match `org_type`, and an organization can't have both |
| | `trg_organization_type_fixed` | Organization, before update | An organization's type can't change after registration |
| | `ResetIncidentEmbedding` | IncidentReport, before update | Clears `embedded_at` when a report's text or details change, so search indexes it again |

## Stored procedures

| Code | Procedure | What it does |
|---|---|---|
| SP1 | `RegisterOrganizationForProgram(org, program)` | Enrolls an organization only if it is Approved, the program is Active, and it hasn't joined already |
| SP2 | `CommitToRequirement(org, requirement, qty, expected_date)` | Makes a pledge as one transaction (see below) |
| | `CancelCommitment(commitment)` | Cancels a pledge as one transaction, returning only the undelivered units to stock and to the requirement |
| SP3 | `RecordAidDistribution(household, program, product, org, team, qty, date, notes)` | Records aid as one transaction, refusing it if the household got the same product in the same program within the product's interval |
| SP4 | `GenerateRequirementGapReport(program or NULL, threshold_pct)` | Lists needs in active programs below a fulfillment percentage, largest unmet quantity first |

## Views

| View | What it shows |
|---|---|
| DisasterImpactSummary | One row per disaster: people affected, places, camps, households, aid units, active organizations and teams |
| ActiveProgramSummary | One row per active program: organizations, needs, required, pledged, delivered and % fulfilled |
| OrgFulfillmentLeaderboard | Organizations ranked inside each program by units delivered |
| RequirementGapView | Every need with its unmet and unpledged quantity and % fulfilled |
| BeneficiaryAidHistory | Every aid record with household, program, product, organization and team names |
| CampOccupancyView | Households and people in each camp, compared with its capacity |

The SQL and sample results for these views, and for the other reporting queries, are in [4-queries.md](4-queries.md).

## Indexes and query optimization

MySQL indexes every primary key, UNIQUE constraint and foreign key automatically. On top of those we added indexes for the columns the screens filter and sort by: status, severity, priority, dates, roles and the search pipeline's `embedded_at`. There are 64 secondary indexes in total.

Two indexes were designed for specific queries:

- **`idx_aid_repeat_check (beneficiary_id, product_id, program_id, distribution_date)` on AidDistribution.** Before recording aid, SP3 runs:

  ```sql
  SELECT MAX(distribution_date) FROM AidDistribution
   WHERE beneficiary_id = ? AND product_id = ? AND program_id = ?;
  ```

  The three equality columns come first and the date last, so MySQL can jump to the last entry for that household, product and program without reading any rows.
- **`idx_requirement_status` on ResourceRequirement**, for the gap report and the needs list, which filter by `fulfillment_status`.

### EXPLAIN results (sample data, 17 aid records and 17 requirements)

| Query | Without the index | With the index |
|---|---|---|
| SP3's repeat-aid check | `type ALL`, 17 rows read (full table scan) | "Select tables optimized away": answered from the index alone |
| `WHERE fulfillment_status = 'Unfulfilled'` | `type ALL`, 17 rows read | `type ref` on `idx_requirement_status`, 5 rows read |

To reproduce the "without" plans, add `IGNORE INDEX (...)` to the query:

```sql
EXPLAIN SELECT MAX(distribution_date) FROM AidDistribution
 WHERE beneficiary_id = 1 AND product_id = 1 AND program_id = 1;

EXPLAIN SELECT MAX(distribution_date) FROM AidDistribution
IGNORE INDEX (idx_aid_repeat_check, fk_aid_product, fk_aid_program, fk_aid_org, fk_aid_team, idx_aid_date)
 WHERE beneficiary_id = 1 AND product_id = 1 AND program_id = 1;
```

With sample data, the time difference is too small to measure. What matters is the plan: a full scan reads more rows with every new record, and the index lookup doesn't.

Two more choices keep the reports fast and correct:

- **Totals before joins.** Views such as ActiveProgramSummary, OrgFulfillmentLeaderboard and CampOccupancyView group each child table in a subquery first and then join the results. Joining pledges and deliveries directly would repeat rows and multiply the sums.
- **Stored running totals.** The needs list reads `quantity_committed` and `quantity_fulfilled` directly instead of grouping Commitment and Fulfillment for every row (see [2-normalization.md](2-normalization.md)).

## Transactions

Every write that touches more than one row runs as a single transaction. If any check fails, the procedure rolls back and nothing is saved.

### SP2: making a pledge

```sql
START TRANSACTION;
-- Lock the need and the organization's stock, so nobody else can change them
SELECT ... FROM ResourceRequirement WHERE requirement_id = p_requirement_id FOR UPDATE;
SELECT quantity_available FROM OrgInventory
 WHERE org_id = p_org_id AND product_id = v_product_id FOR UPDATE;
-- Check: program Active, organization enrolled, enough stock,
--        pledge not more than what is still needed, sensible delivery date.
-- Any failed check: SIGNAL, and the handler runs ROLLBACK.
INSERT INTO Commitment (...) VALUES (...);
UPDATE OrgInventory SET quantity_available = quantity_available - p_qty WHERE ...;
UPDATE ResourceRequirement SET quantity_committed = quantity_committed + p_qty WHERE ...;
COMMIT;
```

**Why the locks matter.** If two coordinators pledge the last 10 units of the same need at the same moment, the second `SELECT ... FOR UPDATE` waits until the first transaction commits. It then reads the new total and is refused. `tests/test_pack3.py` runs this with two threads and checks that exactly one pledge succeeds.

**A refused pledge changes nothing.** This output is from the sample database. Requirement 13 needs 150 units and already has 80 pledged, so a pledge of 100 is too much:

```
mysql> CALL CommitToRequirement(16, 13, 100, DATE_ADD(CURRENT_DATE, INTERVAL 7 DAY));
ERROR 1644 (45000): Commitment exceeds the remaining required quantity.
```

After the error, `quantity_committed` is still 80 and the organization's stock is still 430.

### Other transactions

| Operation | What is done together |
|---|---|
| `CancelCommitment` | Locks the pledge, works out what was never delivered, returns it to stock and to the requirement, and marks the pledge Cancelled |
| SP3 `RecordAidDistribution` | Locks the household's row, checks the interval since the last hand-out of that product, then inserts the aid record. Locking the household means two teams can't record the same aid at once. |
| Declaring a disaster (API) | The disaster and its first affected place are inserted together, so a disaster always has a place |
| Registering an organization (API) | The Organization row and its GovernmentUnit or NonGovernmentOrg row are inserted together |
| Logging a delivery | The Fulfillment insert and trigger T1's updates to the requirement and the pledge run in the same statement, so they succeed or fail together |

More refusals from the sample database:

```
mysql> INSERT INTO Fulfillment (commitment_id, quantity_delivered, delivery_method) VALUES (12, 81, 'Direct');
ERROR 1644 (45000): Total delivered quantity cannot exceed the committed quantity.

mysql> CALL RecordAidDistribution(1, 1, 1, 3, 3, 1, CURRENT_DATE, NULL);
ERROR 1644 (45000): This household already received this product in this program within the redistribution interval.
```

## Database accounts

| Account | Can do | Can't do |
|---|---|---|
| `root` | Everything. Used only by `db/build.py` and the tests. | |
| App account (`MYSQL_USER`) | Read all tables, run the procedures, insert and update most tables | Delete anything; write to Commitment or AidDistribution except through SP2, SP3 and CancelCommitment; write to AuditLog; edit running totals or a logged delivery's quantity |
| Search account (`SEARCH_MYSQL_USER`) | Read all tables, update `embedded_at` on IncidentReport and ReliefProgram | Change any other column |

The grants are in [51_search_account.sql](../db/51_search_account.sql) and [52_app_account.sql](../db/52_app_account.sql).
