# Pack 5: incident reports and semantic search

**Owner:** Fatima Zahra

You own what teams write from the field, and the search that answers questions about it, such as "Which places reported water shortages last week?" 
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

## Where to start

- **Requirements:** proposal sections 2.3 (FR-B05), 2.4 (FR-R07) and 2.6.
- **Columns:** the IncidentReport row of section 3.3.
- **Search tools:** the `chromadb` and `groq` packages are already in `requirements.txt`. ChromaDB can turn text into vectors for you, so you do not need a separate embedding model.

Steps for the search part:

1. Read reports and program summaries where `embedded_at` is empty, using the search account.
2. Store each one in ChromaDB with IDs such as `report_7` and `program_3`, plus its disaster, program, location, date and severity. ChromaDB can only compare numbers with "before" and "after", so store the date as a number such as 20260908.
3. Set `embedded_at` once it is stored.
4. For a question, find the closest passages, with optional filters, and ask the language model for a short answer that cites the report and program IDs.

## Watch out

- You can start the search part now, before MySQL is ready, with a few sample reports in a Python list.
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
