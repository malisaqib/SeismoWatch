# 2. Functional dependencies and normalization

This document lists the functional dependencies (FDs) of every table and shows that each table is in Boyce-Codd normal form (BCNF). It ends with the one planned exception and with the dependencies we considered and rejected.

**Rule used.** A table is in BCNF when, for every non-trivial FD X → Y that holds in it, X is a superkey. BCNF implies 3NF, which implies 2NF and 1NF. So for each table we list every determinant and check that it is a candidate key.

## First normal form

Every column holds one atomic value, and no table has a repeating group:

- **Camps** are rows in their own table (ReliefCamp), not a list inside a location.
- **A household's home address** is three columns (`origin_village`, `origin_tehsil`, `origin_district`), not one text field.
- **What a program needs** is one ResourceRequirement row per (program, place, product), not columns such as `food_qty`, `tent_qty`.
- **Stock** is one OrgInventory row per (organization, product).
- **Audit snapshots** are JSON documents, but the database only stores and returns them whole. They are never searched or updated in parts, so each snapshot is used as a single value.

## Second normal form

Only tables with a composite primary key can have a partial dependency:

- **ReliefCamp** `(location_id, camp_no)`. `camp_name`, `capacity` and `camp_status` describe one camp, so they need both columns: camp 1 in Harnai and camp 1 in Ziarat are different camps.
- **OrgInventory** `(org_id, product_id)`. `quantity_available` and `last_updated` describe one organization's stock of one product. Neither column alone determines them.

Every other table has a single-column surrogate primary key, so no partial dependency is possible.

## Dependencies by table

In the table below, "→ all" means the left side determines every other column. Each left side is a primary key or is declared `UNIQUE NOT NULL` (or `UNIQUE` on a nullable column, see Beneficiary), so each is a candidate key.

| Table | Functional dependencies | Candidate keys |
|---|---|---|
| DisasterType | disaster_type_id → all; type_name → all | {disaster_type_id}, {type_name} |
| Disaster | disaster_id → all | {disaster_id} |
| DisasterLocation | location_id → all; (disaster_id, district, tehsil) → all | {location_id}, {disaster_id, district, tehsil} |
| ReliefCamp | (location_id, camp_no) → camp_name, capacity, camp_status | {location_id, camp_no} |
| AuditLog | log_id → all | {log_id} |
| Organization | org_id → all; org_name → all; contact_email → all | {org_id}, {org_name}, {contact_email} |
| GovernmentUnit | org_id → government_tier, parent_authority | {org_id} |
| NonGovernmentOrg | org_id → all; registration_number → all | {org_id}, {registration_number} |
| SystemUser | user_id → all; email → all | {user_id}, {email} |
| ReliefProgram | program_id → all | {program_id} |
| ProgramEnrollment | enrollment_id → all; (program_id, org_id) → all | {enrollment_id}, {program_id, org_id} |
| OrgInventory | (org_id, product_id) → quantity_available, last_updated | {org_id, product_id} |
| Product | product_id → all; product_name → all | {product_id}, {product_name} |
| ResourceRequirement | requirement_id → all; (program_id, location_id, product_id) → all | {requirement_id}, {program_id, location_id, product_id} |
| Commitment | commitment_id → all | {commitment_id} |
| Fulfillment | fulfillment_id → all | {fulfillment_id} |
| FieldTeam | team_id → all | {team_id} |
| Beneficiary | beneficiary_id → all; head_cnic → all (when it is given) | {beneficiary_id}, {head_cnic} |
| AidDistribution | distribution_id → all | {distribution_id} |
| IncidentReport | report_id → all | {report_id} |

In every row, each determinant is a candidate key, so each table is in BCNF.

### Notes on some of the tables

- **Beneficiary.** `head_cnic` may be NULL, because many displaced families have no CNIC with them. When it is given it is unique (`uq_beneficiary_cnic`) and identifies the household, so it is a candidate key for every household that has one.
- **ResourceRequirement.** The natural key (program, place, product) is also enforced with `UNIQUE`, so the same need can't be posted twice. `requirement_id` is a surrogate key that Commitment refers to.
- **ProgramEnrollment.** The surrogate `enrollment_id` and the natural key `(program_id, org_id)` are both keys. The UNIQUE constraint is what stops an organization joining a program twice.
- **GovernmentUnit and NonGovernmentOrg** share their key with Organization (`org_id` is both PK and FK), so a subclass row has nothing that depends on anything except the organization it describes.

## The planned exception: stored running totals

ResourceRequirement stores `quantity_committed` and `quantity_fulfilled`, and the statuses derived from them:

- `quantity_committed` equals the sum of the requirement's active pledges.
- `quantity_fulfilled` equals the sum of its deliveries.
- `fulfillment_status` follows from (`quantity_required`, `quantity_fulfilled`): Unfulfilled at 0, Fulfilled once it is reached, Partially Fulfilled in between. That is the FD {quantity_required, quantity_fulfilled} → fulfillment_status, whose left side is not a key.
- `Commitment.commitment_status` becomes Fulfilled when its deliveries reach the pledged quantity.

Strictly, these columns are redundant: they could be worked out with SUM and CASE every time. **We keep them on purpose**, because every screen and report reads them (the needs list, the gap view, SP4, the program summary), and adding them up on every read would mean grouping two more tables each time.

The usual risk of redundancy is an update anomaly, where the copy and the source drift apart. We remove that risk in the database itself:

| Column | The only code that changes it |
|---|---|
| `quantity_committed` | SP2 `CommitToRequirement` (adds) and `CancelCommitment` (takes back what was never delivered) |
| `quantity_fulfilled`, `fulfillment_status`, `commitment_status = 'Fulfilled'` | Trigger T1 after each delivery |

The app's MySQL account has no UPDATE right on these columns, and it can't write to Commitment directly. So no client can change a total without the matching pledge or delivery. The fulfillment percentage itself is never stored: views and SP4 calculate it.

## Dependencies we considered and rejected

- **district → province (DisasterLocation).** In real life a district lies in one province. We don't treat it as a dependency of this schema, because the database has no reference list of districts: the admin types a district name for each affected place, and names can be spelt differently or reused. Province is stored on the location because every map and filter needs it. If a reference list of districts were added later, the clean design would be a `District(district_id, district_name, province)` table that DisasterLocation points to.
- **origin_tehsil → origin_district (Beneficiary).** Not an FD: tehsil names such as "Saddar" and "City" repeat across many districts.
- **team_id → org_id (AidDistribution).** Not an FD. `org_id` is the organization whose supplies were handed out, and `team_id` is the team that handed them out (or NULL for aid given at a camp gate). In a joint distribution, one organization's team can hand out another organization's supplies.
- **team_id → location_id (IncidentReport).** Not an FD. A report records where the incident happened, and a team based in one tehsil can report on a neighbouring one.
- **leader_name → leader_phone (FieldTeam).** Not an FD of this schema. The leader's name and phone describe one deployment, and SeismoWatch doesn't model people outside SystemUser.
