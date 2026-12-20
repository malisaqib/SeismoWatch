# Individual reflection: Fatima Zahra Mustapha

**Part 5: incident reports and semantic search**

## What I built

My part lets field teams file reports and lets coordinators search them by meaning instead of by exact words. I wrote the IncidentReport table, the trigger that resets a report's `embedded_at` when it changes, the restricted search account, and the search layer: the pipeline that reads reports from MySQL and stores them as vectors in ChromaDB, the retriever, the answer generator, the incident report routes, the Reports and Search screen, and the tests.

## What was difficult

The hardest design question was keeping MySQL as the single source of truth while the vectors live in ChromaDB. My solution was the `embedded_at` column. The pipeline indexes only reports that are new or changed, then records the time it indexed them. If a report is edited, a trigger sets `embedded_at` back to NULL, so the next refresh indexes it again. Running a refresh twice adds nothing the second time.

Security was the second question. The search pipeline doesn't need to change any data, so it gets its own MySQL account that can read everything but can update only the `embedded_at` columns. Even a bug in the search code can't change a report.

I also had to make sure the answers are honest. The language model only sees the reports the retriever found, and it must cite their IDs. If the reports don't cover the question, it answers "Not enough data" instead of guessing.

## What I learned

- Semantic search finds reports about "water shortage" even when they say "tankers have not arrived", which keyword search would miss.
- Filtering by disaster, district or date before ranking keeps the results relevant.
- A small, separate database account is an easy way to limit what a component can damage.

## Working in the team

My part depends on the field teams and users from other parts, so I started the search code with a few sample reports in a Python list, and moved to the real table once it was merged. Next time I'd agree on the report table's columns with the field team owner earlier.
