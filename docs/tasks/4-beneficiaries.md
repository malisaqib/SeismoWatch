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

## What you can reuse

| Old file | Use it for | Change |
|---|---|---|
| `sql/tables.sql` | All three tables | MySQL syntax. FieldTeam gains `program_id`, `leader_phone` and `withdrawal_date`. Beneficiary gains `camp_no` and `vulnerable_members`. Address is now village, tehsil and district. |
| `sql/view_aid_history.sql` | BeneficiaryAidHistory. The joins are correct. | Rename columns. Add `beneficiary_id` filters in the query that reads it. |
| `app/routers/beneficiaries.py` | Routes | Read columns by name. Record aid by calling SP3, not with INSERT. |
| `app/schemas/beneficiaries.py` | Request and response shapes | Update the field names |
| `sql/seed.sql` | Sample data | Match the new columns. Remove the `setval` lines. |

The old project has no household or field team screen, and no SP3, T4 or camp occupancy view. Write those from the proposal. For screen layout, copy the style of `ui/Home.py` once Ali has added it.

## SP3, step by step

1. Start a transaction and lock the household's row with `SELECT ... FOR UPDATE`, so two officers cannot record the same item at once.
2. Read the product's `redistribution_interval_days`.
3. Find the last time this household got this product in this program.
4. If that is too recent, reject it with a clear message. Otherwise insert the row and commit.

## Watch out

- Do not copy the old `uq_distribution` constraint. It is replaced by the interval rule in SP3.
- A household's camp must be in its own location. Use one foreign key on both columns: (`location_id`, `camp_no`).
- CNIC is 13 digits with no dashes. The old sample data has dashes. Several households may have no CNIC.
- If no date is given, set today's date in SP3. Sending NULL fails, even with a default on the column.
- For coverage and occupancy, count households and people in separate subqueries before joining.

## Done when

- [ ] The same product inside the interval is rejected. After the interval it is accepted.
- [ ] A camp from another location is rejected.
- [ ] Two households with no CNIC are accepted. Two with the same CNIC are not.
- [ ] Camp occupancy counts people, using family size, as well as households.
