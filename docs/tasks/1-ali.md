# Pack 1: setup, disasters, camps and audit

**Owner:** Ali

You set up what everyone else builds on, so do the setup first. You also own the start of the story: a disaster is declared, its places are listed, and camps are opened.

## Build

| File | What it does | Covers |
|---|---|---|
| `docker-compose.yml`, `db/build.py` | Starts MySQL 8.0 and runs the files in `db/` in number order | Setup |
| `requirements.txt` | Python packages for the API, screens and search, including `mysql-connector-python` | Setup |
| `app/database.py` | Connection pool and `get_cursor(user_id)`: dictionary rows, sets `@app_user_id`, commits or rolls back | Setup |
| `app/main.py` | Starts the API. Load every file in `app/routers/` automatically so nobody else edits this file. | Setup |
| `ui/Home.py`, `ui/api.py`, `ui/components.py` | Home page, API calls and shared styling | Setup |
| `db/02_disasters.sql` | DisasterType, Disaster, DisasterLocation, ReliefCamp, AuditLog, with indexes | FR-D10 |
| `db/21_trigger_disaster_audit.sql` | T2: log changes to severity **and** status, with old value, new value, user and time | FR-D02, FR-A05 |
| `db/41_view_disaster_impact.sql` | DisasterImpactSummary | FR-R05, FR-D09 |
| `db/52_app_account.sql` | App account that must use SP2 and SP3 to write pledges and aid | Plan question |
| `db/62_seed_disasters.sql` | Sample data | |
| `app/routers/disasters.py`, `app/routers/audit.py` | Disaster types, disasters, locations, camps, audit search | FR-A03, FR-A04, FR-A06, FR-A07, FR-R09 |
| `ui/pages/1_Disasters.py`, `2_Map.py`, `9_Audit.py` | Screens | |

## Where to start

Follow the proposal: section 2.1 for the requirements, and the DisasterType, Disaster, DisasterLocation, ReliefCamp and AuditLog rows of section 3.3 for the columns.

## Watch out

- Joining all the child tables in the impact view multiplies the sums. Total each table in its own subquery, then join.
- Latitude must be 23 to 38 and longitude 60 to 78.
- Changing a disaster's severity with no user set should still work and log an empty user.

## Done when

- [ ] A teammate can clone the repo, run one command and get a working empty database.
- [x] Adding the same tehsil to a disaster twice is rejected.
- [x] Changing severity or status adds exactly one audit row. Changing only the description adds none.
- [ ] Routes and screens for disasters, places, camps and the audit log work.
- [ ] The impact numbers match totals you add up by hand from the sample data.
