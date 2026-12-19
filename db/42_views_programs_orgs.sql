-- needs: ResourceRequirement, Commitment, Fulfillment
-- ActiveProgramSummary (FR-D09) and OrgFulfillmentLeaderboard (FR-R03).

CREATE VIEW ActiveProgramSummary AS
SELECT
    rp.program_id,
    rp.program_name,
    rp.disaster_id,
    d.disaster_name,
    rp.objectives,
    rp.summary,
    rp.start_date,
    rp.end_date,
    rp.closeout_date,
    rp.status,
    COALESCE(enrollment_totals.active_organization_count, 0)
        AS active_organization_count,
    COALESCE(requirement_totals.requirement_count, 0) AS requirement_count,
    COALESCE(requirement_totals.quantity_required, 0) AS quantity_required,
    COALESCE(requirement_totals.quantity_committed, 0) AS quantity_committed,
    COALESCE(requirement_totals.quantity_fulfilled, 0) AS quantity_fulfilled,
    CASE
        WHEN COALESCE(requirement_totals.quantity_required, 0) = 0 THEN 0
        ELSE ROUND(
            100 * requirement_totals.quantity_fulfilled
                / requirement_totals.quantity_required,
            2
        )
    END AS fulfillment_pct
FROM ReliefProgram rp
JOIN Disaster d ON d.disaster_id = rp.disaster_id
LEFT JOIN (
    SELECT
        program_id,
        COUNT(*) AS active_organization_count
    FROM ProgramEnrollment
    WHERE enrollment_status = 'Active'
    GROUP BY program_id
) AS enrollment_totals ON enrollment_totals.program_id = rp.program_id
LEFT JOIN (
    SELECT
        program_id,
        COUNT(*) AS requirement_count,
        SUM(quantity_required) AS quantity_required,
        SUM(quantity_committed) AS quantity_committed,
        SUM(quantity_fulfilled) AS quantity_fulfilled
    FROM ResourceRequirement
    GROUP BY program_id
) AS requirement_totals ON requirement_totals.program_id = rp.program_id
WHERE rp.status = 'Active';

CREATE VIEW OrgFulfillmentLeaderboard AS
SELECT
    rp.program_id,
    rp.program_name,
    o.org_id,
    o.org_name,
    COALESCE(delivery_totals.total_units_delivered, 0)
        AS total_units_delivered,
    RANK() OVER (
        PARTITION BY rp.program_id
        ORDER BY COALESCE(delivery_totals.total_units_delivered, 0) DESC
    ) AS rank_within_program
FROM ProgramEnrollment pe
JOIN ReliefProgram rp ON rp.program_id = pe.program_id
JOIN Organization o ON o.org_id = pe.org_id
LEFT JOIN (
    SELECT
        rr.program_id,
        c.org_id,
        SUM(COALESCE(commitment_deliveries.quantity_delivered, 0))
            AS total_units_delivered
    FROM Commitment c
    JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
    LEFT JOIN (
        SELECT
            commitment_id,
            SUM(quantity_delivered) AS quantity_delivered
        FROM Fulfillment
        GROUP BY commitment_id
    ) AS commitment_deliveries
        ON commitment_deliveries.commitment_id = c.commitment_id
    GROUP BY rr.program_id, c.org_id
) AS delivery_totals
    ON delivery_totals.program_id = rp.program_id
   AND delivery_totals.org_id = o.org_id;
