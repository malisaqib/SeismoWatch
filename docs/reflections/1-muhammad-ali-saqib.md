# Individual reflection: Muhammad Ali Saqib

**Part 1: setup, disasters, camps and the audit trail**

## What I built

I set up the project so that five people could work on one database at the same time. `db/build.py` starts MySQL in Docker and runs our numbered SQL files in order. A file can say which tables it needs, and it waits until they exist, so nobody had to wait for someone else's pull request before testing their own work. I wrote the plan and the task briefs that split the work into five parts.

My own tables were DisasterType, Disaster, DisasterLocation, ReliefCamp and AuditLog. ReliefCamp is a weak entity: camp 3 only means something inside one tehsil, so its key is the location plus the camp number. I wrote trigger T2, which records every change to a disaster's severity or status, with the old value, the new value and the user, and the DisasterImpactSummary view. Later I added sign-in (hashed passwords and signed tokens), the limited MySQL account the app uses, the Field Teams and Households screens, and a test that runs the whole story from declaring a disaster to searching a report.

## What was difficult

The hardest part was the audit log. A trigger doesn't know which app user is making a change, only which MySQL account is. I solved this by having the app set a session variable, `@app_user_id`, on every connection, which the trigger then reads. I also learned why the audit log should have no foreign keys: its entries must stay even when the records they describe are changed.

DisasterImpactSummary taught me a lesson about joins. Joining locations, households and aid in one query repeats rows, so the totals come out several times too large. Giving each total its own subquery keeps every number correct.

## What I learned

- Rules belong in the database. Once the app account couldn't delete rows or edit totals, I stopped worrying about bugs in the Python code breaking the data.
- Testing a rule means testing both sides: one case that must work and one that must be refused.
- Planning the order of the SQL files early saved us from foreign key errors when everyone's work was merged.

## Working in the team

Reviewing everyone's pull requests showed me how much a clear brief helps: when the table and column names are fixed from the start, work from different people fits together. Next time I'd agree the sample data IDs on the first day, because several of our files refer to each other's rows.
