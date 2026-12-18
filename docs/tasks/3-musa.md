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

## Where to start

- **Requirements:** proposal sections 2.1 (FR-A03 products, FR-A09, FR-A10), 2.2 (FR-O04 to FR-O07), 2.4 (FR-R01, FR-R02) and 2.5.
- **Columns:** the Product, ResourceRequirement, Commitment and Fulfillment rows of section 3.3.
- **Examples to follow:** `db/21_trigger_disaster_audit.sql` for a trigger, `db/02_disasters.sql` for tables, `app/routers/disasters.py` for routes.

## SP2, step by step

1. Start a transaction.
2. Lock the requirement row, then the stock row, with `SELECT ... FOR UPDATE`. Always lock in this order, including in CancelCommitment.
3. Check that the program is active, the organization is enrolled, the stock is enough, and the pledge fits in what is still required.
4. Insert the commitment, lower the stock, raise `quantity_committed`.
5. Commit. If anything fails, roll back and pass the error on.

## Watch out

- T1 only adds the new delivery to `quantity_fulfilled`. It never changes `quantity_committed`. Recounting pledges by joining them to deliveries counts each pledge once per delivery.
- In sample data, start both totals at 0 and create pledges by calling SP2. Otherwise T1 counts deliveries twice.
- CancelCommitment returns only the undelivered part to stock, and lowers `quantity_committed` by the same amount.

## Done when

- [ ] Pledging more than the stock, or more than is still needed, is rejected and changes nothing.
- [ ] Two people pledging the last units at the same time cannot both succeed.
- [ ] Delivering in two parts gives the right total and status. Delivering too much is rejected.
- [ ] Cancelling after a partial delivery returns the right amount.
- [ ] A requirement in a different disaster's location is rejected.
