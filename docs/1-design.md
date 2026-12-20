# 1. Design and rationale

SeismoWatch is a shared MySQL database for disaster relief in Pakistan. It records what each affected place needs, which organization pledged it, what actually arrived, which households received aid, and what field teams report from the ground.

## The problem

When we looked at how relief is coordinated after floods and earthquakes, the main problem was information, not a shortage of supplies:

1. **No shared list of needs.** Each agency keeps its own spreadsheet, so nobody can see what a tehsil still needs.
2. **A pledge is not a delivery.** A need looks covered because someone promised it, while nothing has arrived.
3. **Some families get aid twice and others get none.** Every organization keeps its own household list.
4. **Field reports get lost.** Updates arrive as chat messages and can't be searched later.

## The flow the database supports

1. An admin declares a **disaster**, with its affected **places** (tehsils) and **relief camps**.
2. The admin sets up a **relief program** for the disaster. Approved **organizations** join it.
3. The program posts **resource requirements**: how much of which product each place needs.
4. Organizations **pledge** (commit) from their stock, then **deliver**, often in several parts.
5. **Field teams** register **households** and record the **aid** each one receives.
6. Teams file **incident reports**, which can be searched by meaning.

Every rule in this flow lives inside MySQL (constraints, triggers, stored procedures and transactions), so no app, script or report tool can skip it.

## Entities

There are 20 tables in five areas. Each area was designed and built by one team member.

| Area | Owner | Tables |
|---|---|---|
| 1. Disasters | Muhammad Ali Saqib | DisasterType, Disaster, DisasterLocation, ReliefCamp, AuditLog |
| 2. Organizations | Muhammad Shahmeer Shaheedi | Organization, GovernmentUnit, NonGovernmentOrg, SystemUser, ReliefProgram, ProgramEnrollment, OrgInventory |
| 3. Logistics | Muhammad Musa Bin Mansha | Product, ResourceRequirement, Commitment, Fulfillment |
| 4. Field work | Maryam Ateeq | FieldTeam, Beneficiary, AidDistribution |
| 5. Reports | Fatima Zahra Mustapha | IncidentReport (plus the search layer) |

## ER diagram

![SeismoWatch ER diagram](ER_Diagram.png)

A PDF copy is in [ER_Diagram.pdf](ER_Diagram.pdf). Notation: PK, FK and UQ mark primary keys, foreign keys and unique columns. Lines use crow's foot notation (a bar is one, a circle is zero, a fork is many). The thick double line is an identifying relationship, the circle with a **d** is a disjoint specialization, and dashed lines show which user created, approved or verified a record.

## Relationships

| Relationship | Cardinality | How it is stored |
|---|---|---|
| DisasterType classifies Disaster | 1 to many | `Disaster.disaster_type_id` |
| Disaster affects DisasterLocation | 1 to many (at least one) | `DisasterLocation.disaster_id`. The API saves a disaster and its first place in one transaction. |
| DisasterLocation hosts ReliefCamp | 1 to many, identifying | ReliefCamp's key is `(location_id, camp_no)` |
| Disaster has ReliefProgram | 1 to many | `ReliefProgram.disaster_id` |
| Organization enrolls in ReliefProgram | many to many | ProgramEnrollment, `UNIQUE (program_id, org_id)` |
| Organization holds stock of Product | many to many | OrgInventory, key `(org_id, product_id)` |
| ReliefProgram needs Product at DisasterLocation | ternary | ResourceRequirement, `UNIQUE (program_id, location_id, product_id)` |
| Organization pledges to ResourceRequirement | many to many | Commitment |
| Commitment is delivered by Fulfillment | 1 to many | `Fulfillment.commitment_id` (partial deliveries) |
| Organization employs SystemUser | 1 to many (admins have none) | `SystemUser.org_id`, with a CHECK |
| SystemUser approves Organization, creates ReliefProgram, verifies Fulfillment, submits IncidentReport | 1 to many | `approved_by`, `created_by`, `verified_by`, `submitted_by` |
| Organization sends FieldTeam to a DisasterLocation under a ReliefProgram | 1 to many from each | FieldTeam's three foreign keys |
| Household (Beneficiary) is registered at a DisasterLocation, optionally lodged in a ReliefCamp | 1 to many | `Beneficiary.location_id`, composite FK `(location_id, camp_no)` |
| Household receives Product from Organization under ReliefProgram | many to many | AidDistribution (one row per hand-out) |
| FieldTeam files IncidentReport | 1 to many | `IncidentReport.team_id` |

## Enhanced ER features

- **Specialization (disjoint, complete).** Every Organization is exactly one of GovernmentUnit or NonGovernmentOrg, chosen by `org_type`. Each subclass table shares the parent's key (`org_id` is both PK and FK). A foreign key can't check "exactly one, and the right one", so triggers in `db/24_trigger_org_subclass.sql` reject a subclass row that doesn't match `org_type`, and stop `org_type` from changing later.
- **Weak entity.** "Camp 3" only means something inside one tehsil, so ReliefCamp has no key of its own. Its key is the owner's key plus a partial key: `(location_id, camp_no)`. Deleting a location deletes its camps (`ON DELETE CASCADE`).
- **Associative entities.** ProgramEnrollment, OrgInventory, ResourceRequirement, Commitment and AidDistribution resolve many-to-many (or ternary) relationships and carry their own data, such as dates, quantities and status.
- **Composite and derived attributes.** A household's home address (village, tehsil, district) is a composite attribute stored as three columns. A requirement's fulfillment percentage is derived, so it is calculated in views and never stored.

## Design decisions

1. **Rules belong in the database.** Every rule that protects the data is a constraint, trigger or procedure, so it holds for the API, the screens, MySQL Workbench and any future client. The app connects with a limited account that cannot bypass them (see [3-schema-and-rules.md](3-schema-and-rules.md)).
2. **Pledges and deliveries are separate tables.** A Commitment is a promise. A Fulfillment is something that arrived. One pledge can arrive in several parts, and a need is only "Fulfilled" when the delivered quantity reaches the required quantity.
3. **Running totals are stored on purpose.** `quantity_committed` and `quantity_fulfilled` on ResourceRequirement could be computed with SUMs. We store them because every dashboard reads them, and only SP2, CancelCommitment and trigger T1 can change them (the app account has no UPDATE right on those columns). See [2-normalization.md](2-normalization.md).
4. **Repeat aid is checked per interval, not blocked forever.** AidDistribution deliberately has no `UNIQUE (beneficiary, product, program)`. A household may get the same product again once the product's `redistribution_interval_days` has passed, whichever organization gives it. Procedure SP3 checks this inside a transaction.
5. **CNIC is optional but unique.** Many displaced families have no CNIC with them. `head_cnic` can be NULL, and MySQL's UNIQUE index allows many NULLs but never two equal CNICs. A CHECK makes sure a given CNIC is 13 digits.
6. **A household's camp must be in its own place.** The foreign key from Beneficiary to ReliefCamp uses both columns, `(location_id, camp_no)`, so a household registered in Harnai can't be put in a Ziarat camp.
7. **Nothing is deleted.** Disasters are closed, programs closed out, products retired, teams withdrawn and pledges cancelled. The app account has no DELETE right. This keeps history intact for reports.
8. **The audit log has no foreign keys.** Its entries must outlive the records and users they describe, so AuditLog stores plain IDs and JSON snapshots. Only triggers write to it.
9. **MySQL stays the source of truth for search.** ChromaDB holds vectors of reports and programs, but each document is read from MySQL, and `embedded_at` records when it was indexed. A trigger clears `embedded_at` when a report changes, so it is indexed again.
10. **Least privilege.** The search pipeline uses its own account, which can read everything but can only update the `embedded_at` columns.

## Sample data

`python db/build.py` loads sample data from `db/61_*.sql` to `db/69_*.sql`. Every table has at least 10 rows: 10 disasters across 10 disaster types, 14 affected places, 13 camps, 20 organizations (10 government units, 10 NGOs), 18 users, 10 programs, 22 enrollments, 10 products, 17 requirements, 17 pledges, 15 deliveries, 13 field teams, 16 households, 17 aid records, 30 incident reports and 12 audit entries. Pledges, deliveries, enrollments and aid are loaded through the same procedures and triggers the app uses, so every running total is worked out by MySQL. Names and figures are illustrative.
