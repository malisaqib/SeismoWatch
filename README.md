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
