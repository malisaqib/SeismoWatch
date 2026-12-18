# Pack 2: organizations, users, programs and stock

**Owner:** Shahmeer

You own who is allowed to take part: accounts, organizations and their approval, relief programs, enrolment, and what stock each organization has.

## Build

| File | What it does | Covers |
|---|---|---|
| `db/01_organizations_users.sql` | Organization, GovernmentUnit, NonGovernmentOrg, SystemUser, with indexes | FR-D10 |
| `db/03_programs.sql` | ReliefProgram, ProgramEnrollment | FR-D10 |
| `db/05_inventory.sql` | OrgInventory, key (`org_id`, `product_id`) | FR-D10 |
| `db/31_sp_enroll.sql` | SP1 RegisterOrganizationForProgram | FR-D05, FR-O03 |
| `db/42_views_programs_orgs.sql` | ActiveProgramSummary, OrgFulfillmentLeaderboard | FR-D09, FR-R03 |
| `db/61_seed_organizations.sql`, `63_seed_programs.sql`, `65_seed_inventory.sql` | Sample data | |
| `app/routers/users.py` | Create, edit and deactivate accounts | FR-A01 |
| `app/routers/organizations.py` | Register, approve, stock, leaderboard, reliability, own dashboard | FR-A02, FR-O01, FR-O02, FR-O09, FR-R03, FR-R04 |
| `app/routers/programs.py` | Create a program, change its status, enrol, withdraw | FR-A08, FR-O03 |
| `ui/pages/3_Organizations.py`, `4_Programs.py` | Screens | |

## Where to start

- **Requirements:** proposal sections 2.1 (FR-A01, FR-A02, FR-A08) and 2.2.
- **Columns:** the Organization, GovernmentUnit, NonGovernmentOrg, SystemUser, ReliefProgram, ProgramEnrollment and OrgInventory rows of section 3.3.
- **Examples to follow:** `db/02_disasters.sql` for tables, `app/routers/disasters.py` for routes, `ui/pages/1_Disasters.py` for screens.

## Watch out

- **Your file runs first, so merge it first.** Organization and SystemUser point at each other. Create Organization without the `approved_by` foreign key, create SystemUser, then add that key with ALTER TABLE.
- In the leaderboard, total the deliveries per commitment before joining, or each pledge is counted once per delivery. FR-R03 ranks within one program, not across all of them.
- Put `/leaderboard` above `/{org_id}` in the router, or `leaderboard` is read as an ID.
- Insert the Organization row and its subclass row in one transaction.
- Store password hashes, never the passwords.
- Add sign-in, so people cannot pick any user ID. Replace the check in `app/current_user.py` and the ID box in `ui/components.py`. Until then the audit log trusts whatever ID is typed.

## Done when

- [ ] A coordinator or field officer without an organization is rejected. An admin without one is accepted.
- [ ] SP1 rejects a Pending organization, a program that is not Active, and a second enrolment.
- [ ] Approving an organization records who did it and the date.
- [ ] Reliability is correct for a pledge that was delivered in two parts.
