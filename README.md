# SeismoWatch

A shared database for disaster response in Pakistan. It tracks what each place needs, who pledged it, what arrived, and which households received aid.

CS220 Database Design and Implementation, Fall 2026.

- Database: MySQL 8
- Application: Python (FastAPI for the API, Streamlit for the screens)
- Extension: semantic search over field reports with ChromaDB

## Start here

1. Read [docs/PLAN.md](docs/PLAN.md) for who does what and in which order.
2. Open your own brief in [docs/tasks](docs/tasks).
3. Read the MySQL notes in [docs/PORTING.md](docs/PORTING.md) before you reuse any old SQL.

## Folders

| Folder | What goes in it |
|---|---|
| `db/` | Numbered SQL files. They run in number order. |
| `app/` | Database connection, API routes and request/response schemas |
| `ui/` | Streamlit screens, one file per page |
| `search/` | Embedding, retrieval and answer generation |
| `tests/` | Tests for the database rules and the API |

## Credits

Parts of this project are adapted from DisasterLink, an earlier CS220 project (Spring 2026) by Ali Saqib, Asjad Abbas and Aliza Taimur: [asjad3/DBproject](https://github.com/asjad3/DBproject) and [malisaqib/AI-disaster-management](https://github.com/malisaqib/AI-disaster-management).
