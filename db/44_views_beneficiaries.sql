-- needs: Beneficiary, AidDistribution, FieldTeam, ReliefCamp, ReliefProgram, Product, Organization
-- BeneficiaryAidHistory (FR-B04, FR-D09) and CampOccupancyView (FR-R08, FR-D09).

-- One row per distribution, with the names filled in, so a household's aid
-- across every program and organization can be read in one place.
CREATE VIEW BeneficiaryAidHistory AS
SELECT
    ad.distribution_id,
    ad.beneficiary_id,
    b.head_name,
    b.head_cnic,
    ad.program_id,
    rp.program_name,
    ad.product_id,
    p.product_name,
    p.unit_of_measure,
    ad.quantity_distributed,
    ad.distribution_date,
    ad.org_id,
    o.org_name,
    ad.team_id,
    ft.team_name,
    ad.notes
FROM AidDistribution ad
JOIN Beneficiary b    ON b.beneficiary_id = ad.beneficiary_id
JOIN ReliefProgram rp ON rp.program_id = ad.program_id
JOIN Product p        ON p.product_id = ad.product_id
JOIN Organization o   ON o.org_id = ad.org_id
LEFT JOIN FieldTeam ft ON ft.team_id = ad.team_id;

-- One row per camp. Households and people are totalled in their own subquery,
-- then joined, so a camp with no households still shows with zeros.
CREATE VIEW CampOccupancyView AS
SELECT
    rc.location_id,
    rc.camp_no,
    rc.camp_name,
    rc.camp_status,
    rc.capacity,
    dl.district,
    dl.tehsil,
    COALESCE(occupancy.households, 0) AS households,
    COALESCE(occupancy.people, 0)     AS people,
    ROUND(100 * COALESCE(occupancy.people, 0) / rc.capacity, 1) AS occupancy_pct
FROM ReliefCamp rc
JOIN DisasterLocation dl ON dl.location_id = rc.location_id
LEFT JOIN (
    SELECT location_id,
           camp_no,
           COUNT(*)         AS households,
           SUM(family_size) AS people
      FROM Beneficiary
     WHERE camp_no IS NOT NULL
     GROUP BY location_id, camp_no
) AS occupancy
       ON occupancy.location_id = rc.location_id
      AND occupancy.camp_no = rc.camp_no;
