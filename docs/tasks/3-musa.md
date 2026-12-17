# Pack 3: needs, pledges and deliveries

**Owner:** Musa

You own the centre of the system: what is needed, who promised it, and what arrived. This pack has the most database logic.

## Build

| File | What it does | Covers |
|---|---|---|
| `db/04_products_requirements.sql` | Product, ResourceRequirement, with indexes | FR-D10 |
| `db/06_commitments_fulfillments.sql` | Commitment, Fulfillment, with indexes | FR-D10 |
| `db/22_triggers_logistics.sql` | T1 (update totals), T3 (block over-delivery), T4 for requirements (same disaster) | FR-D01, FR-D03, FR-D04 |
| `db/32_sp_commitments.sql` | SP2 CommitToRequirement, SP4 gap report, CancelCommitment | FR-D06, FR-D08, FR-O06 |
| `db/43_view_requirement_gap.sql` | RequirementGapView | FR-D09, FR-R01 |
| `db/64_seed_requirements.sql`, `66_seed_commitments.sql` | Sample data | |
| `app/routers/products.py` | Add, edit and retire products | FR-A03 |
| `app/routers/requirements.py` | Add needs, browse open needs with filters, summary and gap report | FR-A09, FR-O04, FR-R01, FR-R02 |
| `app/routers/commitments.py` | Pledge, cancel, log a delivery, verify a delivery | FR-O05, FR-O06, FR-O07, FR-A10 |
| `ui/pages/5_Needs_and_Pledges.py` | Screen | |

## What you can reuse

| Old file | Use it for | Change |
|---|---|---|
| `sql/tables.sql` | Product, requirement, commitment and fulfillment tables | MySQL syntax. Add the new columns from the proposal. "Partial" is now "Partially Fulfilled". |
| `sql/trigger_t1.sql` | The status steps only | Rewrite the totals. See below. |
| `sql/sp_gap_report.sql` | SP4. The query is correct. | Make it a procedure. It was called SP2 in the old project. |
| `sql/view_gap.sql` | RequirementGapView | Small syntax changes |
| `app/routers/programs.py` | `gap_report` route only | Move it to `requirements.py` |
| `ui/page_programs.py` | Gap report tab only | Move it to your page |
| `sql/seed.sql` | Sample data | Match the new columns. Remove the `setval` lines. |

T3, T4, SP2 and CancelCommitment have no old version. Write them from the proposal.

## SP2, step by step

1. Start a transaction.
2. Lock the requirement row, then the stock row, with `SELECT ... FOR UPDATE`. Always lock in this order, including in CancelCommitment.
3. Check that the program is active, the organization is enrolled, the stock is enough, and the pledge fits in what is still required.
4. Insert the commitment, lower the stock, raise `quantity_committed`.
5. Commit. If anything fails, roll back and pass the error on.

## Watch out

- The old T1 adds a pledge once per delivery: 1,200 pledged shows as 2,400. The new T1 only adds the new delivery to `quantity_fulfilled`. It never changes `quantity_committed`.
- In sample data, start both totals at 0 and create pledges by calling SP2. Otherwise T1 counts deliveries twice.
- CancelCommitment returns only the undelivered part to stock, and lowers `quantity_committed` by the same amount.

## Done when

- [ ] Pledging more than the stock, or more than is still needed, is rejected and changes nothing.
- [ ] Two people pledging the last units at the same time cannot both succeed.
- [ ] Delivering in two parts gives the right total and status. Delivering too much is rejected.
- [ ] Cancelling after a partial delivery returns the right amount.
- [ ] A requirement in a different disaster's location is rejected.
