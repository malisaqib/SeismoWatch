# Individual reflection: Muhammad Musa Bin Mansha

**Part 3: needs, pledges and deliveries**

## What I built

My part is the core of the logistics: Product, ResourceRequirement, Commitment and Fulfillment. The main idea is that a pledge is not a delivery. An organization pledges (a Commitment), and what arrives is recorded separately (a Fulfillment), often in several parts.

I wrote three triggers. T1 updates the delivered total and the status after every delivery. T3 refuses a delivery that would go over the pledge or one against a cancelled pledge. T4 makes sure a need's place belongs to the same disaster as its program. I also wrote SP2 (making a pledge), CancelCommitment, SP4 (the gap report) and the RequirementGapView, the API routes for products, needs, pledges and deliveries, the Needs and Pledges screen, and the tests.

## What was difficult

SP2 was the hardest part. A pledge touches three tables: it adds a Commitment, takes the units out of the organization's stock, and adds them to the need's committed total. All three must happen or none of them. I wrapped them in one transaction with an error handler that rolls back.

Then I had to think about two coordinators pledging the last units at the same moment. Without locks, both could read "10 left" and both succeed. Using `SELECT ... FOR UPDATE` on the need and the stock makes the second transaction wait until the first commits, and then it sees the new total and is refused. I tested this with two threads running at once, and exactly one pledge succeeds.

Cancelling was harder than it looked. If part of a pledge was already delivered, only the undelivered part should go back to stock and to the need.

## What I learned

- Transactions are about more than "all or nothing". Locking decides what other people can see and change while you work.
- Stored totals are only safe if exactly one piece of code changes them. We made sure only SP2, CancelCommitment and T1 can, and the app account can't edit them.
- `GREATEST()` and `FIELD()` are small functions that make reports much easier to read.

## Working in the team

My tables sit between Shahmeer's organizations and Maryam's aid records, so I had to agree on names and IDs with both. Next time I'd write the concurrency test at the same time as the procedure, because it is the only test that shows the locks working.
