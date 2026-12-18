# Pack 4: field teams, households and aid

**Owner:** Maryam (to confirm)

You own the last step: field teams go out, families are registered, and each family's aid is recorded without duplicates.

## Build

| File | What it does | Covers |
|---|---|---|
| `db/07_field_beneficiaries.sql` | FieldTeam, Beneficiary, AidDistribution, with indexes | FR-D10 |
| `db/23_trigger_field_team.sql` | T4 for field teams: the location must be in the program's disaster | FR-D04 |
| `db/33_sp_aid_distribution.sql` | SP3 RecordAidDistribution | FR-D07, FR-B03 |
| `db/44_views_beneficiaries.sql` | BeneficiaryAidHistory, CampOccupancyView | FR-D09, FR-B04, FR-R08 |
| `db/67_seed_beneficiaries.sql` | Sample data | |
| `app/routers/field_teams.py` | Deploy and withdraw teams | FR-O08 |
| `app/routers/beneficiaries.py` | Register, update status, move camp, record aid, history, coverage, occupancy | FR-B01, FR-B02, FR-B03, FR-B04, FR-R06, FR-R08 |
| `ui/pages/6_Field_Teams.py`, `7_Households.py` | Screens | |

## Where to start

- **Requirements:** proposal sections 2.2 (FR-O08), 2.3 (FR-B01 to FR-B04) and 2.4 (FR-R06, FR-R08).
- **Columns:** the FieldTeam, Beneficiary and AidDistribution rows of section 3.3. The camp link is explained under R20 in section 3.4.
- **Examples to follow:** `db/02_disasters.sql` for tables, `app/routers/disasters.py` for routes, `ui/pages/1_Disasters.py` for screens.

## SP3, step by step

1. Start a transaction and lock the household's row with `SELECT ... FOR UPDATE`, so two officers cannot record the same item at once.
2. Read the product's `redistribution_interval_days`.
3. Find the last time this household got this product in this program.
4. If that is too recent, reject it with a clear message. Otherwise insert the row and commit.

## Watch out

- Do not add a UNIQUE constraint on household, product and program. Repeat aid is allowed after the interval, and SP3 checks that.
- A household's camp must be in its own location. Use one foreign key on both columns: (`location_id`, `camp_no`).
- CNIC is 13 digits with no dashes. Several households may have no CNIC.
- If no date is given, set today's date in SP3. Sending NULL fails, even with a default on the column.
- For coverage and occupancy, count households and people in separate subqueries before joining.

## Done when

- [ ] The same product inside the interval is rejected. After the interval it is accepted.
- [ ] A camp from another location is rejected.
- [ ] Two households with no CNIC are accepted. Two with the same CNIC are not.
- [ ] Camp occupancy counts people, using family size, as well as households.
