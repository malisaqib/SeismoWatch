# 4. Reporting queries

These are the twelve main reporting queries in SeismoWatch, from all five parts of the project. Six are views, one is a stored procedure, and five run from the API. Each one is shown with the question it answers, the SQL techniques it uses, and its output on the sample database (`python db/build.py`). Long outputs are cut to the first rows.

| # | Query | Area | Techniques |
|---|---|---|---|
| 1 | DisasterImpactSummary | Disasters | View, one correlated subquery per total |
| 2 | Audit trail search | Disasters | Optional filters built as parameters, date range |
| 3 | ActiveProgramSummary | Organizations | View, grouped derived tables, LEFT JOIN, CASE |
| 4 | OrgFulfillmentLeaderboard | Organizations | View, nested grouping, `RANK() OVER (PARTITION BY ...)` |
| 5 | Organization reliability | Organizations | LEFT JOIN to grouped subquery, conditional SUM, CASE |
| 6 | An organization's pledges by program | Organizations | Three-table join, grouped subquery, GROUP BY |
| 7 | RequirementGapView | Logistics | View, five-table join, derived columns, GREATEST |
| 8 | Gap report (SP4) | Logistics | Procedure, parameter filter, ORDER BY FIELD() |
| 9 | BeneficiaryAidHistory | Field work | View, five-table join with an outer join |
| 10 | CampOccupancyView | Field work | View, grouped derived table on a composite key, LEFT JOIN |
| 11 | Coverage by product category | Field work | COUNT(DISTINCT), GROUP BY |
| 12 | Latest status of each team | Reports | CTE, `ROW_NUMBER() OVER (PARTITION BY ...)`, LEFT JOIN |

---

## 1. DisasterImpactSummary

**Question:** how big is each disaster, and how much of the response has reached it?

Each total has its own subquery. Joining locations, camps, households, aid and teams in one query would repeat rows and multiply the sums.

```sql
CREATE VIEW DisasterImpactSummary AS
SELECT d.disaster_id, d.disaster_name, dt.type_name AS disaster_type,
       d.severity_level, d.status, d.declaration_date,
       (SELECT COALESCE(SUM(dl.affected_population), 0) FROM DisasterLocation dl
         WHERE dl.disaster_id = d.disaster_id) AS affected_population,
       (SELECT COUNT(*) FROM DisasterLocation dl
         WHERE dl.disaster_id = d.disaster_id) AS location_count,
       (SELECT COUNT(*) FROM ReliefCamp rc
          JOIN DisasterLocation dl ON dl.location_id = rc.location_id
         WHERE dl.disaster_id = d.disaster_id) AS camp_count,
       (SELECT COUNT(*) FROM Beneficiary b
          JOIN DisasterLocation dl ON dl.location_id = b.location_id
         WHERE dl.disaster_id = d.disaster_id) AS registered_households,
       (SELECT COALESCE(SUM(b.family_size), 0) FROM Beneficiary b
          JOIN DisasterLocation dl ON dl.location_id = b.location_id
         WHERE dl.disaster_id = d.disaster_id) AS registered_people,
       (SELECT COALESCE(SUM(ad.quantity_distributed), 0) FROM AidDistribution ad
          JOIN ReliefProgram rp ON rp.program_id = ad.program_id
         WHERE rp.disaster_id = d.disaster_id) AS units_distributed,
       (SELECT COUNT(DISTINCT pe.org_id) FROM ProgramEnrollment pe
          JOIN ReliefProgram rp ON rp.program_id = pe.program_id
         WHERE rp.disaster_id = d.disaster_id
           AND pe.enrollment_status = 'Active') AS active_organizations,
       (SELECT COUNT(*) FROM FieldTeam ft
          JOIN ReliefProgram rp ON rp.program_id = ft.program_id
         WHERE rp.disaster_id = d.disaster_id
           AND ft.team_status = 'Active') AS active_field_teams
FROM Disaster d
JOIN DisasterType dt ON dt.disaster_type_id = d.disaster_type_id;
```

```
disaster_name                   status  affected  places camps households units orgs teams
Indus Valley Floods             Closed    715000       3     1          0     0    0     0
Tharparkar Drought              Active    380000       2     2          2     3    3     2
Karachi Monsoon Urban Flooding  Closed    180000       1     1          0     0    2     0
Harnai Earthquake               Active    125000       2     3          8     9    2     3
Jacobabad Heatwave              Closed     95000       1     0          0     0    2     0
```

## 2. Audit trail search

**Question:** who changed what, from what to what, and when? Used by the Audit screen (`GET /audit`). Every filter is optional: the API adds a condition only for the filters that are filled in, and always passes the values as parameters. The search below is "changes to disasters made by user 1".

```sql
SELECT *
  FROM AuditLog
 WHERE table_name = 'Disaster'          -- table_name filter
   AND changed_by = 1                   -- changed_by filter
-- AND record_id = ?                    -- record filter
-- AND changed_at >= ?                  -- from date
-- AND changed_at <  ? + INTERVAL 1 DAY -- to date, the whole last day included
 ORDER BY changed_at DESC, log_id DESC
 LIMIT 100;
```

```
log_id record_id old_value                                          new_value                                        changed_by
    12        10 {"status": "Active", "severity_level": "High"}     {"status": "Closed", "severity_level": "High"}            1
    11        10 {"status": "Active", "severity_level": "Critical"} {"status": "Active", "severity_level": "High"}            1
    10         9 {"status": "Recovery", "severity_level": "High"}   {"status": "Closed", "severity_level": "High"}            1
     9         9 {"status": "Active", "severity_level": "High"}     {"status": "Recovery", "severity_level": "High"}          1
```

The index `idx_audit_record (table_name, record_id)` serves searches for one record, and `idx_audit_user` and `idx_audit_time` serve the user and date filters.

## 3. ActiveProgramSummary

**Question:** for each active program, how many organizations have joined, and how much of what it needs has been pledged and delivered?

Enrollments and requirements are each grouped in their own derived table, then joined, so neither multiplies the other.

```sql
CREATE VIEW ActiveProgramSummary AS
SELECT rp.program_id, rp.program_name, rp.disaster_id, d.disaster_name, rp.status,
       COALESCE(e.active_organization_count, 0) AS active_organization_count,
       COALESCE(r.requirement_count, 0)        AS requirement_count,
       COALESCE(r.quantity_required, 0)        AS quantity_required,
       COALESCE(r.quantity_committed, 0)       AS quantity_committed,
       COALESCE(r.quantity_fulfilled, 0)       AS quantity_fulfilled,
       CASE WHEN COALESCE(r.quantity_required, 0) = 0 THEN 0
            ELSE ROUND(100 * r.quantity_fulfilled / r.quantity_required, 2)
       END AS fulfillment_pct
FROM ReliefProgram rp
JOIN Disaster d ON d.disaster_id = rp.disaster_id
LEFT JOIN (SELECT program_id, COUNT(*) AS active_organization_count
             FROM ProgramEnrollment WHERE enrollment_status = 'Active'
            GROUP BY program_id) e ON e.program_id = rp.program_id
LEFT JOIN (SELECT program_id, COUNT(*) AS requirement_count,
                  SUM(quantity_required) AS quantity_required,
                  SUM(quantity_committed) AS quantity_committed,
                  SUM(quantity_fulfilled) AS quantity_fulfilled
             FROM ResourceRequirement GROUP BY program_id) r ON r.program_id = rp.program_id
WHERE rp.status = 'Active';
```

(Simplified: the view also returns objectives, summary and dates.)

```
program_name                         orgs needs required pledged delivered  pct
Swat Flash Flood Relief                 3     3      480     330       300 62.50
Makran Coast Cyclone Recovery           3     2      290     190       160 55.17
Thar Drought Water and Food Support     3     4     1300     730       590 45.38
Gojal Recovery Essentials               2     2      100      80        45 45.00
Neelum Landslide Shelter Program        3     2      210     140        70 33.33
Harnai Emergency Relief                 2     4      530     210       120 22.64
```

## 4. OrgFulfillmentLeaderboard

**Question:** inside each program, which organization has delivered the most?

Deliveries are summed per pledge, then per (program, organization), then ranked within each program. `RANK()` gives tied organizations the same place.

```sql
CREATE VIEW OrgFulfillmentLeaderboard AS
SELECT rp.program_id, rp.program_name, o.org_id, o.org_name,
       COALESCE(t.total_units_delivered, 0) AS total_units_delivered,
       RANK() OVER (PARTITION BY rp.program_id
                    ORDER BY COALESCE(t.total_units_delivered, 0) DESC) AS rank_within_program
FROM ProgramEnrollment pe
JOIN ReliefProgram rp ON rp.program_id = pe.program_id
JOIN Organization o   ON o.org_id = pe.org_id
LEFT JOIN (
    SELECT rr.program_id, c.org_id,
           SUM(COALESCE(cd.quantity_delivered, 0)) AS total_units_delivered
      FROM Commitment c
      JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
      LEFT JOIN (SELECT commitment_id, SUM(quantity_delivered) AS quantity_delivered
                   FROM Fulfillment GROUP BY commitment_id) cd
             ON cd.commitment_id = c.commitment_id
     GROUP BY rr.program_id, c.org_id
) t ON t.program_id = rp.program_id AND t.org_id = o.org_id;
```

```
program_name                         org_name                            delivered rank
Swat Flash Flood Relief              Indus Health Volunteers                   180    1
Swat Flash Flood Relief              Safe Shelter Trust                        120    2
Swat Flash Flood Relief              Khyber Pakhtunkhwa PDMA                     0    3
Thar Drought Water and Food Support  Clean Water Alliance Pakistan             300    1
Thar Drought Water and Food Support  Crescent Community Food Bank              250    2
Thar Drought Water and Food Support  District Administration Tharparkar         40    3
```

## 5. Organization reliability

**Question:** of everything an organization pledged, how much did it actually deliver, and how many pledges did it cancel? (`GET /organizations/{id}/reliability`)

```sql
SELECT o.org_id, o.org_name,
       COALESCE(SUM(c.quantity_committed), 0) AS quantity_committed,
       COALESCE(SUM(COALESCE(d.quantity_delivered, 0)), 0) AS quantity_delivered,
       CASE WHEN COALESCE(SUM(c.quantity_committed), 0) = 0 THEN 0
            ELSE ROUND(SUM(COALESCE(d.quantity_delivered, 0)) / SUM(c.quantity_committed), 4)
       END AS reliability_ratio,
       COALESCE(SUM(c.commitment_status = 'Cancelled'), 0) AS cancelled_commitments
  FROM Organization o
  LEFT JOIN Commitment c ON c.org_id = o.org_id
  LEFT JOIN (SELECT commitment_id, SUM(quantity_delivered) AS quantity_delivered
               FROM Fulfillment GROUP BY commitment_id) d
         ON d.commitment_id = c.commitment_id
 WHERE o.org_id = ?
 GROUP BY o.org_id, o.org_name;
```

```
org_id org_name                                committed delivered reliability cancelled
     9 AJK State Disaster Management Authority        30         0      0.0000         1
    13 Indus Health Volunteers                       210       180      0.8571         0
    15 Safe Shelter Trust                            220       190      0.8636         0
    16 Clean Water Alliance Pakistan                 380       300      0.7895         0
```

## 6. An organization's pledges by program

**Question:** in each program, how much has my organization pledged and how much has it delivered? (`GET /organizations/me/dashboard`, shown on the Organizations screen to a signed-in coordinator)

Deliveries are summed per pledge first, so a pledge delivered in two parts is not counted twice.

```sql
SELECT rp.program_id, rp.program_name,
       SUM(c.quantity_committed)                   AS quantity_committed,
       SUM(COALESCE(deliveries.quantity_delivered, 0)) AS quantity_delivered
  FROM Commitment c
  JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
  JOIN ReliefProgram rp       ON rp.program_id = rr.program_id
  LEFT JOIN (SELECT commitment_id, SUM(quantity_delivered) AS quantity_delivered
               FROM Fulfillment GROUP BY commitment_id) AS deliveries
         ON deliveries.commitment_id = c.commitment_id
 WHERE c.org_id = ?               -- the signed-in coordinator's organization
 GROUP BY rp.program_id, rp.program_name
 ORDER BY rp.start_date DESC, rp.program_id DESC;
```

For Edhi Relief Foundation (organization 3):

```
program_id program_name              quantity_committed quantity_delivered
         1 Harnai Emergency Relief                  210                120
         2 Gojal Recovery Essentials                 20                  0
```

## 7. RequirementGapView

**Question:** for every need, how much is still missing, and how much nobody has even pledged yet?

```sql
CREATE VIEW RequirementGapView AS
SELECT rr.requirement_id, rr.program_id, rp.program_name, rp.status AS program_status,
       rp.disaster_id, d.disaster_name, rr.location_id, dl.province, dl.district, dl.tehsil,
       rr.product_id, p.product_name, p.category, p.unit_of_measure,
       rr.priority, rr.fulfillment_status, rr.needed_by_date,
       rr.quantity_required, rr.quantity_committed, rr.quantity_fulfilled,
       GREATEST(rr.quantity_required - rr.quantity_fulfilled, 0) AS unmet_quantity,
       GREATEST(rr.quantity_required - rr.quantity_committed, 0) AS uncommitted_quantity,
       CASE WHEN rr.quantity_required = 0 THEN 0.00
            ELSE ROUND(100.0 * rr.quantity_fulfilled / rr.quantity_required, 2)
       END AS fulfillment_pct
FROM ResourceRequirement rr
JOIN ReliefProgram rp    ON rp.program_id = rr.program_id
JOIN Disaster d          ON d.disaster_id = rp.disaster_id
JOIN DisasterLocation dl ON dl.location_id = rr.location_id
JOIN Product p           ON p.product_id = rr.product_id;
```

```
program_name                         tehsil  product_name               priority required delivered unmet   pct
Thar Drought Water and Food Support  Mithi   Wheat Flour Bag (20 kg)    High          500       250   250 50.00
Thar Drought Water and Food Support  Chachro Jerry Can (20 litres)      High          250        40   210 16.00
Harnai Emergency Relief              Harnai  Family Food Pack           Critical      200        40   160 20.00
Harnai Emergency Relief              Ziarat  Water Purification Tablets High          150         0   150  0.00
Swat Flash Flood Relief              Bahrain Family Food Pack           Critical      300       150   150 50.00
```

## 8. Gap report (SP4)

**Question:** which needs in an active program are below a given percentage, most urgent first?

`GenerateRequirementGapReport(program_id, threshold_pct)` takes a program (or NULL for all) and a threshold, and sorts by unmet quantity, then priority (with `FIELD()`), then the date needed.

```sql
SELECT ...same columns as RequirementGapView...
  FROM ResourceRequirement rr
  JOIN ReliefProgram rp ON ... JOIN Disaster d ON ... JOIN DisasterLocation dl ON ... JOIN Product p ON ...
 WHERE rp.status = 'Active'
   AND (p_program_id IS NULL OR rr.program_id = p_program_id)
   AND (CASE WHEN rr.quantity_required = 0 THEN 0.00
             ELSE ROUND(100.0 * rr.quantity_fulfilled / rr.quantity_required, 2) END) < p_threshold_pct
 ORDER BY unmet_quantity DESC,
          FIELD(rr.priority, 'Critical', 'High', 'Medium', 'Low'),
          rr.needed_by_date, rr.requirement_id;
```

`CALL GenerateRequirementGapReport(6, 70);`

```
requirement_id tehsil  product_name            priority required delivered unmet   pct
            11 Mithi   Wheat Flour Bag (20 kg) High          500       250   250 50.00
            12 Chachro Jerry Can (20 litres)   High          250        40   210 16.00
            13 Chachro Oral Rehydration Salts  Medium        150         0   150  0.00
```

## 9. BeneficiaryAidHistory

**Question:** everything a household has received, from every program and organization. This is how a field officer sees repeat aid at a glance.

```sql
CREATE VIEW BeneficiaryAidHistory AS
SELECT ad.distribution_id, ad.beneficiary_id, b.head_name, b.head_cnic,
       ad.program_id, rp.program_name, ad.product_id, p.product_name, p.unit_of_measure,
       ad.quantity_distributed, ad.distribution_date,
       ad.org_id, o.org_name, ad.team_id, ft.team_name, ad.notes
FROM AidDistribution ad
JOIN Beneficiary b     ON b.beneficiary_id = ad.beneficiary_id
JOIN ReliefProgram rp  ON rp.program_id = ad.program_id
JOIN Product p         ON p.product_id = ad.product_id
JOIN Organization o    ON o.org_id = ad.org_id
LEFT JOIN FieldTeam ft ON ft.team_id = ad.team_id;   -- aid can be given without a team
```

```
head_name    program_name            product_name               qty date       org_name               team_name
Abdul Rehman Harnai Emergency Relief Family Food Pack             1 2026-11-10 Edhi Relief Foundation Edhi Harnai Distribution Team
Abdul Rehman Harnai Emergency Relief Family Food Pack             1 2026-12-15 Edhi Relief Foundation Edhi Harnai Distribution Team
Rahim Dad    Harnai Emergency Relief Thermal Blanket Set          1 2026-11-20 National Disaster ...  NULL
Rahim Dad    Harnai Emergency Relief Water Purification Tablets   1 2026-12-14 Edhi Relief Foundation Edhi Ziarat Relief Team
```

The two food packs for Abdul Rehman are 35 days apart, more than the product's 30-day interval, so SP3 allowed the second one.

## 10. CampOccupancyView

**Question:** how full is each camp compared with its capacity?

Households are counted per camp in a derived table grouped on the camp's composite key, then joined, so camps with nobody in them still appear with zeros.

```sql
CREATE VIEW CampOccupancyView AS
SELECT rc.location_id, rc.camp_no, rc.camp_name, rc.camp_status, rc.capacity,
       dl.district, dl.tehsil,
       COALESCE(o.households, 0) AS households,
       COALESCE(o.people, 0)     AS people,
       ROUND(100 * COALESCE(o.people, 0) / rc.capacity, 1) AS occupancy_pct
FROM ReliefCamp rc
JOIN DisasterLocation dl ON dl.location_id = rc.location_id
LEFT JOIN (SELECT location_id, camp_no, COUNT(*) AS households, SUM(family_size) AS people
             FROM Beneficiary WHERE camp_no IS NOT NULL
            GROUP BY location_id, camp_no) o
       ON o.location_id = rc.location_id AND o.camp_no = rc.camp_no;
```

```
camp_name                      tehsil   status capacity households people occupancy_pct
Gojal Community Hall           Gojal    Open        200          1      6           3.0
Ziarat Rest House              Ziarat   Open        600          2     13           2.2
Bahrain Government Boys School Bahrain  Open        400          1      8           2.0
Pasni Harbour Shelter          Pasni    Open        500          1      9           1.8
Harnai Cricket Ground          Harnai   Full        900          2     15           1.7
```

## 11. Coverage by product category

**Question:** in one affected place, how many different households have received food, medicine, shelter and so on? (`GET /locations/{id}/coverage`)

`COUNT(DISTINCT ...)` counts a household once even if it received a category several times.

```sql
SELECT p.category, COUNT(DISTINCT ad.beneficiary_id) AS households_reached
  FROM AidDistribution ad
  JOIN Beneficiary b ON b.beneficiary_id = ad.beneficiary_id
  JOIN Product p     ON p.product_id = ad.product_id
 WHERE b.location_id = ?
 GROUP BY p.category;
```

For Harnai (location 4):

```
category households_reached
Food                      3
Medicine                  1
Shelter                   1
```

## 12. Latest status of each team

**Question:** what did each active team say in its most recent report? (Reports and Search screen, "Active teams")

The CTE numbers each team's reports newest first. The outer query keeps only number 1, and the LEFT JOIN keeps teams that haven't reported yet.

```sql
WITH latest AS (
    SELECT report_id, team_id, team_status_reported, report_date,
           ROW_NUMBER() OVER (PARTITION BY team_id
                              ORDER BY report_date DESC, report_id DESC) AS position
      FROM IncidentReport
)
SELECT t.team_id, t.team_name, t.location_id, t.program_id,
       l.district, l.tehsil, o.org_name,
       r.report_id, r.team_status_reported, r.report_date
  FROM FieldTeam t
  JOIN DisasterLocation l ON l.location_id = t.location_id
  JOIN Organization o     ON o.org_id = t.org_id
  LEFT JOIN latest r      ON r.team_id = t.team_id AND r.position = 1
 WHERE t.team_status = 'Active'
 ORDER BY l.district, t.team_id;
```

```
team_name                      district org_name                    report_id status        report_date
Hope Across Borders Pasni Team Gwadar   Hope Across Borders              NULL NULL          NULL
NDMA Harnai Assessment Team    Harnai   National Disaster ...              21 Suspended     2026-12-20 09:00
Edhi Harnai Distribution Team  Harnai   Edhi Relief Foundation             28 Needs Support 2026-12-20 16:00
Sindh PDMA Gojal Support Team  Hunza    Sindh PDMA                         14 Operational   2026-12-20 12:00
```

Dates in the sample data are set relative to the day the database is built, so they will differ on your machine.
