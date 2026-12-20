-- needs: Organization, SystemUser, OrgInventory, ResourceRequirement, Commitment, Fulfillment
-- Sample commitments created via SP2 (CommitToRequirement) and deliveries logged
-- so T1 maintains quantity_fulfilled and commitment_status without double counting.
-- Uses organizations 2 and 3 (leaving org 1 clean for reliability report tests).

CALL CommitToRequirement(3, 1, 80, DATE_ADD(CURRENT_DATE, INTERVAL 14 DAY));
CALL CommitToRequirement(3, 2, 80, DATE_ADD(CURRENT_DATE, INTERVAL 10 DAY));
CALL CommitToRequirement(3, 3, 50, DATE_ADD(CURRENT_DATE, INTERVAL 12 DAY));
CALL CommitToRequirement(2, 5, 60, DATE_ADD(CURRENT_DATE, INTERVAL 10 DAY));
CALL CommitToRequirement(3, 6, 20, DATE_ADD(CURRENT_DATE, INTERVAL 7 DAY));

-- Partial delivery on commitment 1 (requirement 1: 40/200 = 20%, Partially Fulfilled).
INSERT INTO Fulfillment
    (commitment_id, verified_by, quantity_delivered, delivery_date, delivery_method, verified_at)
VALUES
    (1, 1, 40, DATE_SUB(CURRENT_DATE, INTERVAL 2 DAY), 'Direct', CURRENT_TIMESTAMP);

-- Two-part delivery on commitment 2 (requirement 2: 80/80 = 100%, Fulfilled).
INSERT INTO Fulfillment
    (commitment_id, verified_by, quantity_delivered, delivery_date, delivery_method, verified_at)
VALUES
    (2, 1, 50, DATE_SUB(CURRENT_DATE, INTERVAL 3 DAY), 'Via Warehouse', CURRENT_TIMESTAMP),
    (2, NULL, 30, DATE_SUB(CURRENT_DATE, INTERVAL 1 DAY), 'At Camp', NULL);

-- Delivery on commitment 4 (requirement 5: 45/60 = 75%, above 70% gap threshold).
INSERT INTO Fulfillment
    (commitment_id, verified_by, quantity_delivered, delivery_date, delivery_method, verified_at)
VALUES
    (4, 1, 45, DATE_SUB(CURRENT_DATE, INTERVAL 1 DAY), 'Direct', CURRENT_TIMESTAMP);
