# Pack 5: incident reports and semantic search

**Owner:** fzmustaa2008-ui (to confirm)

You own what teams write from the field, and the search that answers questions about it, such as "Which places reported water shortages last week?" Most of this already works in the old project.

## Build

| File | What it does | Covers |
|---|---|---|
| `db/08_incident_reports.sql` | IncidentReport, with indexes | FR-D10 |
| `db/51_search_account.sql` | Account that can read everything but only update `embedded_at` | FR-S04 |
| `db/68_seed_incidents.sql` | Sample reports. Aim for 30 or more so search has something to find. | |
| `search/db_connector.py` | Reads reports and program summaries where `embedded_at` is empty, then fills it in | FR-S01 |
| `search/embed_pipeline.py` | Stores the text and its details in ChromaDB | FR-S01 |
| `search/retriever.py` | Finds the closest passages, with filters for disaster, district and date | FR-S02 |
| `search/generator.py` | Writes a short answer that cites report and program IDs | FR-S02, FR-S03 |
| `app/routers/incidents.py` | Submit and list reports, team status summary | FR-B05, FR-R07 |
| `app/routers/search.py` | Ask a question, refresh the index | FR-S02 |
| `ui/pages/8_Reports_and_Search.py` | Screen | |

## What you can reuse

| Old file | Use it for | Change |
|---|---|---|
| `search/*.py` | The whole search flow | See the list below |
| `sql/tables.sql` | IncidentReport | MySQL syntax. `submitted_by` is now a user ID. `report_date` includes the time. Add `team_status_reported` and `embedded_at`. |
| `app/routers/incidents.py`, `app/routers/rag.py` | Routes | Read columns by name |
| `ui/page_incidents.py`, `ui/page_assistant.py` | Screens | Combine into your page |
| `sql/seed.sql` | Sample data | Match the new columns. Remove the `setval` lines. |

Changes to the search code:

1. In `db_connector.py`, keep the MySQL function and delete the Supabase and PostgreSQL ones.
2. Only read rows where `embedded_at` is empty, and set it after they are stored. The old code re-reads everything each time.
3. Add program summaries. Use IDs such as `program_3` next to `report_7`.
4. Store disaster, program, location, date and severity with each item. ChromaDB can only compare numbers with "before" and "after", so store the date as a number such as 20220908.
5. Make the answer cite `report_id` or `program_id`, not "Source 1".
6. Rename "DisasterLink" in the prompt and collection name.

## Watch out

- You can start now, before MySQL is ready. Set `DB_TYPE=mock` to use the eight sample reports. Fix the import first: `from search.mock_data import MOCK_REPORTS`.
- You need your own free Groq API key. Keep it in `.env` and never commit it.
- If ChromaDB or Groq is down, return a clear message. The rest of the app must keep working.
- If no date is given for a report, set it in Python. Sending NULL fails.
- If someone edits a report later, it must be searched again: set `embedded_at` back to empty when the text changes.

## Done when

- [ ] Running the index twice adds nothing the second time.
- [ ] A question about water shortages returns the right reports, and the cited IDs exist in MySQL.
- [ ] A question the reports cannot answer gets "not enough data".
- [ ] The search account is refused when it tries to change a report's text.
- [ ] The team summary shows each active team once, with its latest status.
