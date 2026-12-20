# Individual reflection: Maryam Ateeq

**Part 4: field teams, households and aid**

## What I built

My part records the work on the ground: FieldTeam, Beneficiary (one row per household) and AidDistribution (one row each time a household is given something). I wrote procedure SP3, which records aid; the field-team version of trigger T4, which keeps a team inside its program's disaster; the BeneficiaryAidHistory and CampOccupancyView views; the sample data; and the API routes for teams and households with their tests.

## What was difficult

The main rule was that a household should not get the same product twice in a short time, whichever organization gives it. A UNIQUE constraint on household, product and program would be simpler, but it would block a family from ever getting a second food pack. Instead, each product has a redistribution interval, and SP3 looks up the last time the household got that product and refuses if it is too soon. SP3 locks the household's row first, so two teams can't record the same aid at the same moment. A composite index on (household, product, program, date) means this check reads the index instead of the whole table.

The CNIC was another design question. Many displaced families have no CNIC with them, so the column must allow NULL, but two households must never share one. MySQL's UNIQUE index allows many NULLs, and a CHECK makes sure a CNIC that is given has 13 digits.

I also learned how useful a composite foreign key is. A household's camp must be in the household's own place, so the foreign key from Beneficiary to ReliefCamp uses both the location and the camp number.

## What I learned

- Some rules can't be a constraint and need a procedure, because they depend on other rows and on dates.
- Views make reports reusable: the aid history view joins five tables once, and every screen that needs it reads the view.
- Counting before joining: CampOccupancyView totals households per camp in a subquery first, so camps with no households still show up.

## Working in the team

I joined the project later than the others, so I relied on the plan and the task brief to catch up. My tables point at tables from three other parts, so I agreed the sample data IDs with them before writing my own.
