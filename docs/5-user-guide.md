# 5. User guide

This guide explains how to install SeismoWatch, sign in, and use each screen.

## Install and start

You need Python 3.11 or newer and [Docker Desktop](https://www.docker.com/products/docker-desktop/), running. You don't need to install MySQL: it runs in a Docker container on port 3307.

```
git clone https://github.com/malisaqib/SeismoWatch.git
cd SeismoWatch
python -m venv .venv
.venv\Scripts\activate          (Mac or Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          (Mac or Linux: cp .env.example .env)
python db/build.py
```

`python db/build.py` starts MySQL, deletes any old SeismoWatch database, and builds it again with tables, rules and sample data. It prints one line per SQL file and ends with `Database 'seismowatch' is ready on port 3307.`

Then start the two parts of the app, each in its own terminal (with the virtual environment active):

```
uvicorn app.main:app --reload
streamlit run ui/Home.py
```

- The screens open at http://localhost:8501.
- The API and its interactive documentation are at http://localhost:8000/docs.

To stop MySQL, run `docker compose stop`.

## Sign in

Use the sign-in box in the side menu. You can browse every screen without signing in, but saving changes needs an account. Every sample account has the password `seismowatch-demo`.

| Email | Role | Organization |
|---|---|---|
| `admin@example.test` | Admin | none |
| `ndma.coordinator@example.test` | Coordinator | National Disaster Management Authority |
| `pdma.coordinator@example.test` | Coordinator | Sindh PDMA |
| `edhi.coordinator@example.test` | Coordinator | Edhi Relief Foundation |
| `north-valley.coordinator@example.test` | Coordinator | North Valley Community Relief (pending approval) |
| `pdma-punjab.coordinator@example.test` | Coordinator | Punjab PDMA |
| `pdma-balochistan.coordinator@example.test` | Coordinator | Balochistan PDMA |
| `pdma-kp.coordinator@example.test` | Coordinator | Khyber Pakhtunkhwa PDMA |
| `sdma-ajk.coordinator@example.test` | Coordinator | AJK SDMA |
| `indus-health.coordinator@example.test` | Coordinator | Indus Health Volunteers |
| `crescent-food.coordinator@example.test` | Coordinator | Crescent Community Food Bank |
| `safe-shelter.coordinator@example.test` | Coordinator | Safe Shelter Trust |
| `clean-water.coordinator@example.test` | Coordinator | Clean Water Alliance Pakistan |
| `hope-across-borders.coordinator@example.test` | Coordinator | Hope Across Borders |
| `ndma.officer@example.test`, `pdma.officer@example.test`, `edhi.officer@example.test`, `clean-water.officer@example.test` | Field officer | NDMA, Sindh PDMA, Edhi, Clean Water Alliance |

What each role can do:

- **Admin:** declare disasters, approve organizations, create programs, post needs, verify deliveries, manage products and accounts.
- **Coordinator:** register an organization, keep its stock up to date, join programs, pledge, log deliveries, and see the organization's own figures.
- **Field officer:** deploy teams, register households, record aid and submit incident reports.

## Screens

### Home

How many disasters are still open, how many places and people they affect, and a table of the open disasters.

### 1. Disasters

- **View and update:** pick a disaster to see its affected places and relief camps. Change its severity or status, or add a place or a camp. Every change of severity or status is written to the audit log by the database.
- **Declare:** enter the disaster and its first affected place. Both are saved together.
- **Disaster types:** add a new type, such as Snowstorm.

### 2. Map

Every affected place as a circle on a map of Pakistan. Larger circles mean more people affected. Click one for its details.

### 3. Organizations

- **Register an organization:** choose Government or NGO first, then fill in the matching details (tier and parent authority, or registration number and focus area).
- **Review registrations (admin):** approve, reject or suspend.
- **User accounts (admin):** create, edit or deactivate user accounts.
- **Stock and reports:** a coordinator updates the organization's stock of each product. Anyone can see an organization's reliability (delivered ÷ pledged), and a coordinator also sees the organization's own pledges by program.

### 4. Programs

- **View:** active programs with organizations, needs and % fulfilled (ActiveProgramSummary). An admin can change a program's status. Closing it records the closeout date.
- **Create (admin):** a new program for a disaster.
- **Enrollment (coordinator):** join an active program (SP1), or withdraw.

### 5. Needs and Pledges

- **Needs:** every requirement with what is pledged, delivered and still missing. An admin can add a need for a place in the program's disaster.
- **Gap report:** needs below a chosen % fulfilled, most urgent first (SP4).
- **Pledges (coordinator):** pledge part of a need from your stock (SP2), or cancel a pledge, which returns what was never delivered.
- **Deliveries:** log a delivery against a pledge. A delivery larger than what is left of the pledge is refused. An admin can mark a delivery as verified.
- **Products (admin):** add, edit or retire products and set how often each can be given to the same household.

### 6. Field Teams

See teams, deploy a new team to a place in its program's disaster, or mark a team as withdrawn.

### 7. Households

- **Find a household:** filter by place and status, or search by name or CNIC. Open a household to see its aid history, update its status or camp, and record aid (SP3). Giving the same product again before its interval has passed is refused, whichever organization tries.
- **Register a household:** a household with its head's name, an optional 13-digit CNIC, family size, home address and current place and camp.
- **Coverage and camps:** how many households in a place have received each category of aid, and how full each camp is.

### 8. Reports and Search

- **Incident reports:** submit a report for your team, and read earlier reports.
- **Active teams:** each active team's latest reported status.
- **AI search:** ask a question in plain English, for example "Which places are short of drinking water?". The answer lists the report IDs it is based on. If the reports don't answer the question, it says "Not enough data."

Search needs a free Groq API key from https://console.groq.com/keys. Put it in `.env` as `GROQ_API_KEY=...` and restart the API. Before the first question, press **Refresh search index**. Refreshing again only adds reports that are new or changed.

### 9. Audit

Every recorded change, newest first, filtered by table, record, user and date.

## A full walk-through

This is the order used in our live demo.

1. Sign in as `admin@example.test`. On **Disasters → Declare**, declare a disaster with one place, then add a camp to that place.
2. On **Organizations → Review registrations**, approve North Valley Community Relief. On **Programs**, create a program for the new disaster. Sign in as `north-valley.coordinator@example.test` and join the program on **Programs → Enrollment**.
3. As the admin, add a need on **Needs and Pledges**. As the coordinator, add stock for that product on **Organizations**, pledge part of the need, then log two deliveries. Try a third delivery larger than what is left: it is refused.
4. Sign in as a field officer. On **Households**, register a family in the camp and record a food pack. Record it again: SP3 refuses it, because the interval has not passed.
5. On **Field Teams**, deploy a team. On **Reports and Search**, submit a report, refresh the search index, and ask a question about it.
6. On **Audit**, see the disaster's changes, with who made them.

## Troubleshooting

| Problem | What to do |
|---|---|
| `MySQL did not start. Is Docker Desktop running?` | Open Docker Desktop, wait until it says it is running, and run `python db/build.py` again. |
| The screens say the API can't be reached | Start the API with `uvicorn app.main:app --reload`. |
| "Sign in before ..." | Sign in from the side menu with an account that has the right role. |
| Search says the key is missing | Add `GROQ_API_KEY` to `.env` and restart the API. |
| The sample data looks wrong after experiments | Run `python db/build.py` again. It rebuilds everything from scratch. |
| Run the tests | `python -m pytest` (uses its own `seismowatch_test` database). |
