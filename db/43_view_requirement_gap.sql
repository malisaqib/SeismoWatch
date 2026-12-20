-- needs: Disaster, DisasterLocation, ReliefProgram, Product, ResourceRequirement
-- RequirementGapView (FR-D09, FR-R01).
-- Computes unmet_quantity, uncommitted_quantity and derived fulfillment_pct.

CREATE VIEW RequirementGapView AS
SELECT
    rr.requirement_id,
    rr.program_id,
    rp.program_name,
    rp.status AS program_status,
    rp.disaster_id,
    d.disaster_name,
    rr.location_id,
    dl.province,
    dl.district,
    dl.tehsil,
    rr.product_id,
    p.product_name,
    p.category,
    p.unit_of_measure,
    rr.priority,
    rr.fulfillment_status,
    rr.needed_by_date,
    rr.quantity_required,
    rr.quantity_committed,
    rr.quantity_fulfilled,
    GREATEST(rr.quantity_required - rr.quantity_fulfilled, 0) AS unmet_quantity,
    GREATEST(rr.quantity_required - rr.quantity_committed, 0) AS uncommitted_quantity,
    CASE
        WHEN rr.quantity_required = 0 THEN 0.00
        ELSE ROUND(100.0 * rr.quantity_fulfilled / rr.quantity_required, 2)
    END AS fulfillment_pct
FROM ResourceRequirement rr
JOIN ReliefProgram rp ON rp.program_id = rr.program_id
JOIN Disaster d ON d.disaster_id = rp.disaster_id
JOIN DisasterLocation dl ON dl.location_id = rr.location_id
JOIN Product p ON p.product_id = rr.product_id;
