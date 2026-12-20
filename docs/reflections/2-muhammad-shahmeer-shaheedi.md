# Individual reflection: Muhammad Shahmeer Shaheedi

**Part 2: organizations, accounts, programs and stock**

## What I built

My part covered the people and organizations that take part in relief: Organization, GovernmentUnit, NonGovernmentOrg, SystemUser, ReliefProgram, ProgramEnrollment and OrgInventory. I also wrote procedure SP1, which lets an organization join a program only when it is approved, the program is active and it hasn't joined already. I wrote the ActiveProgramSummary and OrgFulfillmentLeaderboard views, the program closeout trigger, the API routes for organizations, users and programs, the Organizations and Programs screens, and their tests.

In the presentation I also explain the ER design and the normalization of the whole schema.

## What was difficult

The specialization of Organization into GovernmentUnit and NonGovernmentOrg was the most interesting design problem. A foreign key can make sure a subclass row points at a real organization, but it can't make sure there is exactly one subclass row, or that it is the right one. We solved this in two layers: the API inserts the organization and its subclass row in one transaction, and triggers refuse a subclass row that doesn't match `org_type`.

The leaderboard uses a window function. `RANK() OVER (PARTITION BY program_id ...)` ranks organizations separately inside each program, which would need a much more complicated self-join without it. I also had to add up deliveries per pledge before joining them, or a pledge delivered in two parts would be counted twice.

For normalization, the useful exercise was writing down every functional dependency and checking that each determinant is a candidate key. It made us discuss the one place where we keep redundant data on purpose, the running totals on each need, and how we stop them from drifting: only one procedure and one trigger can change them.

## What I learned

- A clear ER diagram saves arguments later. Once the diagram was agreed, everyone could write code against the same names.
- Constraints such as "everyone except an admin belongs to an organization" are simple to state as a CHECK, and then they hold for every client.
- Authorization belongs on the server. The screens hide buttons, but the API checks the role again.

## Working in the team

My tables are used by almost every other part, so I had to finish them early and keep their names stable. Next time I'd write the sample data for organizations and programs together with the tables, because other people's tests depended on it.
