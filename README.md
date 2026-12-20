# SeismoWatch

A shared database for disaster response in Pakistan. It tracks what each place needs, who pledged it, what arrived, and which households received aid.

CS220 Database Design and Implementation, Fall 2026.

- Database: MySQL 8
- Application: Python (FastAPI for the API, Streamlit for the screens)
- Extension: semantic search over field reports with ChromaDB

## Documentation

| Document | Contents |
|---|---|
| [1. Design and rationale](docs/1-design.md) | The problem, entities, relationships, EER features, ER diagram and design decisions |
| [2. Functional dependencies and normalization](docs/2-normalization.md) | FDs of every table, BCNF proof and the one planned exception |
| [3. Schema, rules, indexes and transactions](docs/3-schema-and-rules.md) | DDL files, constraints, triggers, procedures, views, EXPLAIN analysis, transactions and database accounts |
| [4. Reporting queries](docs/4-queries.md) | Twelve reporting queries with their SQL and sample output |
| [5. User guide](docs/5-user-guide.md) | Installing, signing in and using each screen |
| [ER diagram](docs/ER_Diagram.png) ([PDF](docs/ER_Diagram.pdf)) | All 20 tables with keys and relationships |
| [Individual reflections](docs/reflections) | One page per team member |

How we split and organized the work is in [docs/PLAN.md](docs/PLAN.md), with each person's brief in [docs/tasks](docs/tasks). [docs/MYSQL_NOTES.md](docs/MYSQL_NOTES.md) has the SQL conventions we followed.

## Set up your computer

You need Python 3.11 or newer and [Docker Desktop](https://www.docker.com/products/docker-desktop/), with Docker running. You do not need to install MySQL.

```
git clone https://github.com/malisaqib/SeismoWatch.git
cd SeismoWatch
python -m venv .venv
.venv\Scripts\activate          (on Mac or Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          (on Mac or Linux: cp .env.example .env)
python db/build.py
```

The last command starts MySQL and builds the database. Run it again whenever a file in `db/` changes. It deletes the database and builds it fresh, so keep anything you need in a sample data file.

| To do this | Run |
|---|---|
| Rebuild without sample data | `python db/build.py --empty` |
| Run the tests | `python -m pytest` |
| Start the API | `uvicorn app.main:app --reload`, then open http://localhost:8000/docs |
| Open the app | Start the API first. In a second terminal: `streamlit run ui/Home.py` |
| Look inside with MySQL Workbench | Host 127.0.0.1, port 3307, user `root`, password from `.env` |
| Stop MySQL | `docker compose stop` |

## Sign in

The app has a sign-in box in the side menu. You can look around without signing in, but saving most changes needs an account. Every sample account uses the password `seismowatch-demo`.

| Email | Role | Organization |
|---|---|---|
| `admin@example.test` | Admin | none |
| `ndma.coordinator@example.test` | Organization coordinator | National Disaster Management Authority |
| `pdma.coordinator@example.test` | Organization coordinator | Sindh PDMA |
| `edhi.coordinator@example.test` | Organization coordinator | Edhi Relief Foundation |
| `north-valley.coordinator@example.test` | Organization coordinator | North Valley Community Relief (still pending approval) |
| `ndma.officer@example.test`, `pdma.officer@example.test`, `edhi.officer@example.test` | Field officer | NDMA, Sindh PDMA, Edhi |

There are coordinator accounts for 13 organizations in total. The full list is in the [user guide](docs/5-user-guide.md#sign-in).

The API signs people in with `POST /auth/login` and expects `Authorization: Bearer <token>` after that. In http://localhost:8000/docs, call `/auth/login` first, then paste the token into **Authorize** at the top.

## Semantic search

Searching reports needs a free Groq API key from https://console.groq.com/keys. Put it in `.env` as `GROQ_API_KEY=...`, restart the API, then press **Refresh search index** on the Reports and Search page before asking a question. Everything else works without a key.

## Folders

| Folder | What goes in it |
|---|---|
| `db/` | Numbered SQL files. They run in number order. |
| `app/` | Database connection, API routes and request/response schemas |
| `ui/` | Streamlit screens, one file per page |
| `search/` | Embedding, retrieval and answer generation |
| `tests/` | Tests for the database rules and the API |

