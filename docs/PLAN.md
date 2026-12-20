# Work plan

The work is split into five packs. Each pack covers its own tables, database rules, API routes and screen, so everyone has SQL to present. FR and T/SP codes refer to the project proposal.

## Who does what

| Pack | Owner | Area | Tables | Database rules |
|---|---|---|---|---|
| [1](tasks/1-ali.md) | Ali | Setup, disasters, camps, audit | DisasterType, Disaster, DisasterLocation, ReliefCamp, AuditLog | T2, DisasterImpactSummary |
| [2](tasks/2-shahmeer.md) | Shahmeer | Organizations, users, programs, stock | Organization, GovernmentUnit, NonGovernmentOrg, SystemUser, ReliefProgram, ProgramEnrollment, OrgInventory | SP1, ActiveProgramSummary, OrgFulfillmentLeaderboard |
| [3](tasks/3-musa.md) | Musa | Needs, pledges, deliveries | Product, ResourceRequirement, Commitment, Fulfillment | T1, T3, T4 (requirements), SP2, SP4, RequirementGapView |
| [4](tasks/4-beneficiaries.md) | Maryam | Field teams, households, aid | FieldTeam, Beneficiary, AidDistribution | T4 (field teams), SP3, BeneficiaryAidHistory, CampOccupancyView |
| [5](tasks/5-search.md) | Fatima Zahra | Incident reports, semantic search | IncidentReport | Search account permissions |


## Requirements by pack

| Pack | Requirements |
|---|---|
| 1 | FR-A03 (disaster types), FR-A04, FR-A05, FR-A06, FR-A07, FR-R05, FR-R09, FR-D02 |
| 2 | FR-A01, FR-A02, FR-A08, FR-O01, FR-O02, FR-O03, FR-O09, FR-R03, FR-R04, FR-D05 |
| 3 | FR-A03 (products), FR-A09, FR-A10, FR-O04, FR-O05, FR-O06, FR-O07, FR-R01, FR-R02, FR-D01, FR-D03, FR-D04 (requirements), FR-D06, FR-D08 |
| 4 | FR-O08, FR-B01, FR-B02, FR-B03, FR-B04, FR-R06, FR-R08, FR-D04 (field teams), FR-D07 |
| 5 | FR-B05, FR-R07, FR-S01, FR-S02, FR-S03, FR-S04 |
| Everyone | FR-D09 (your own views), FR-D10 (indexes on your own tables) |

## Order of work

Each stage is finished when its check passes. Add your own dates once you know the course deadlines.

| Stage | What happens | Check |
|---|---|---|
| 0. Setup | Ali adds the MySQL container, the database connection and the empty app. | Everyone can start MySQL and open the app on their own machine. |
| 1. Tables | Everyone writes their tables and indexes. Merge in file-number order, because of foreign keys. | All table files run in order on an empty database with no errors. |
| 2. Rules | Triggers, procedures, views and sample data. | Each rule has one test that should pass and one that should be rejected. |
| 3. App | API routes and screens. | Each requirement in your pack can be shown on screen. |
| 4. Finish | Search, full run-through and report. | The whole story works: declare a disaster, add a need, pledge, deliver, give aid, report, search. |

Pack 5 can start the search part before the tables exist, using a few sample reports kept in a Python list.

## SQL file order

| Files | Contents | Owner |
|---|---|---|
| `01_organizations_users.sql` | Organization, GovernmentUnit, NonGovernmentOrg, SystemUser | Shahmeer |
| `02_disasters.sql` | DisasterType, Disaster, DisasterLocation, ReliefCamp, AuditLog | Ali |
| `03_programs.sql` | ReliefProgram, ProgramEnrollment | Shahmeer |
| `04_products_requirements.sql` | Product, ResourceRequirement | Musa |
| `05_inventory.sql` | OrgInventory | Shahmeer |
| `06_commitments_fulfillments.sql` | Commitment, Fulfillment | Musa |
| `07_field_beneficiaries.sql` | FieldTeam, Beneficiary, AidDistribution | Maryam |
| `08_incident_reports.sql` | IncidentReport | Fatima |
| `21` to `24` | Triggers | Ali, Musa, Maryam, Shahmeer |
| `31` to `33` | Procedures | Shahmeer, Musa, Maryam |
| `41` to `44` | Views | Ali, Shahmeer, Musa, Maryam |
| `51`, `52` | Database accounts | Fatima, Ali |
| `61` to `68` | Sample data, in the same order as the tables | Each table's owner |
| `69` | More sample data, so every table has at least 10 rows | Ali |

`python db/build.py` runs these files in order. If your file uses tables from another pack that may not be merged yet, such as a view or sample data, start it with a line like this:

```sql
-- needs: Beneficiary, FieldTeam
```

The build then skips the file until those tables exist, instead of failing.

Sample data uses fixed IDs so the files can refer to each other. Files 61 to 68 create disasters 1 to 3 and locations 1 to 6 (see `db/62_seed_disasters.sql`). `db/69_seed_more.sql` adds disasters 4 to 10, locations 7 to 14 and more of every other table, and leaves the earlier records unchanged because the tests check them.

## Rules that affect more than one pack

1. **Names.** Use the exact table and column names from the proposal. Others will write code against them before your file is merged. Capital letters matter: in our MySQL, `disaster` and `Disaster` are different tables.
2. **Running totals.** Only SP2 and CancelCommitment change `quantity_committed`. Only T1 changes `quantity_fulfilled`. No Python code updates either one.
3. **Current user.** Use `get_cursor(user_id)` from `app/database.py`. It sets `@app_user_id` for you. T2 reads that value for the audit log.
4. **Read columns by name.** Use `get_cursor()`, which returns rows by column name. Reading `row[0]`, `row[1]` breaks when a column moves.
5. **Errors.** When a trigger or procedure rejects something, the API returns status 400 with the database's message. `app/main.py` already does this, so do not catch those errors in your routes.

## Adding your routes and screens

- **Routes:** add a file in `app/routers/` that defines `router`. It is loaded automatically. `app/routers/disasters.py` is an example to copy.
- **Who is signed in:** add `user_id: CurrentUserId` to any route that saves something, and pass it to `get_cursor(user_id)`. People sign in from the side menu (`POST /auth/login`), and the screens send their token with every call. Use `require_actor(cursor, user_id, {"Admin"})` from `app/authorization.py` when only some roles may do something.
- **Screens:** add a file in `ui/pages/`. Start it with `start_page(...)` and put API calls inside `with show_errors():`. Both are in `ui/components.py`.
- **Tests:** use the `client` fixture for routes, and `root` or `app_user` for SQL rules. See `tests/`.

## Questions the proposal leaves open

Agree on these before stage 2. The suggested answer is in the second column.

| Question | Suggestion |
|---|---|
| FR-O06 (cancel a pledge) has no procedure. | Musa adds `CancelCommitment`, in one transaction like SP2. |
| A direct INSERT into Commitment or AidDistribution skips SP2 and SP3. The proposal says the rules hold for any client. | Done in `52_app_account.sql`. The app account can run the procedures but cannot write to those two tables. It also cannot delete rows or edit the running totals. |
| A disaster must have at least one location. A foreign key cannot enforce that. | Ali creates the disaster and its first location in one transaction. |
| An organization must have exactly one subclass row. Foreign keys cannot enforce that. | Shahmeer inserts both rows in one transaction, and adds a trigger that rejects a subclass row that does not match `org_type`. |

## Git steps for everyone

1. Accept the invitation, then clone: `git clone https://github.com/malisaqib/SeismoWatch.git`
2. Make a branch named after your pack, for example `git checkout -b pack3-tables`.
3. Commit small pieces and push: `git push -u origin pack3-tables`
4. Open a pull request. One other person reads it before it is merged.
5. Run `git pull origin main` before starting each new piece.

Only edit files your pack owns. If you need a change in someone else's file, ask them. Never commit `.env`.
