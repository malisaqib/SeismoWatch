-- needs: IncidentReport, FieldTeam, SystemUser, DisasterLocation, Disaster
-- Thirty illustrative reports, distributed across seeded teams.
-- Choose a real field officer from the same organization as each team.

INSERT INTO IncidentReport
    (report_id, team_id, location_id, submitted_by, report_title, report_body,
     report_date, severity_flag, team_status_reported)
WITH eligible AS (
    SELECT t.team_id, t.location_id, MIN(u.user_id) AS user_id,
           CASE WHEN d.actual_end_date IS NOT NULL
                THEN LEAST(CURRENT_DATE, d.actual_end_date)
                ELSE CURRENT_DATE END AS report_day
    FROM FieldTeam t
    JOIN SystemUser u ON u.org_id = t.org_id AND u.role = 'FieldOfficer'
    JOIN DisasterLocation l ON l.location_id = t.location_id
    JOIN Disaster d ON d.disaster_id = l.disaster_id
    GROUP BY t.team_id, t.location_id, d.actual_end_date
), numbered AS (
    SELECT eligible.*, ROW_NUMBER() OVER (ORDER BY team_id) AS seq,
           COUNT(*) OVER () AS total_teams
    FROM eligible
), topics AS (
    SELECT 1 AS n, 'Drinking water shortage' AS title, 'Families report insufficient clean drinking water. Emergency water tanks and bottled water are urgently required.' AS body, 'Critical' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 2 AS n, 'Water tanker delay' AS title, 'Water tankers have not reached the community. Residents are rationing their remaining drinking water.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 3 AS n, 'Damaged water supply' AS title, 'Pipes and pumps are damaged; the field team requests safe drinking water and purification tablets.' AS body, 'Critical' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 4 AS n, 'Water distribution completed' AS title, 'The team distributed clean drinking water to households and will monitor supplies tomorrow.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 5 AS n, 'Food stocks running low' AS title, 'Food parcels and flour are almost exhausted. Additional supplies are needed for vulnerable families.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 6 AS n, 'Emergency medical care' AS title, 'Health workers require additional first aid kits and medicines for injured residents.' AS body, 'Critical' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 7 AS n, 'Temporary shelter needed' AS title, 'Several households require tents and blankets because their homes are unsafe.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 8 AS n, 'Road access blocked' AS title, 'Debris has blocked the main access road. Delivery vehicles must wait for clearance.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 9 AS n, 'Relief camp registration' AS title, 'Field workers registered displaced households at the local relief camp.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 10 AS n, 'Hygiene supplies requested' AS title, 'Soap and hygiene kits are needed to prevent illness in crowded shelters.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 11 AS n, 'Medical outreach visit' AS title, 'The mobile clinic assessed patients and distributed routine medicines.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 12 AS n, 'Power interruption' AS title, 'Power cuts affected communications and lighting at the relief site.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 13 AS n, 'School supplies delivered' AS title, 'Volunteers delivered notebooks and learning materials to children.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 14 AS n, 'Food distribution complete' AS title, 'The team handed out food parcels and recorded each household served.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 15 AS n, 'Transport support requested' AS title, 'An additional vehicle is needed to move relief supplies efficiently.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 16 AS n, 'Water contamination warning' AS title, 'Residents report muddy and unsafe water. Safe drinking water and purification are urgently needed.' AS body, 'Critical' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 17 AS n, 'Camp overcrowding' AS title, 'Shelter occupancy is high; additional temporary accommodation is requested.' AS body, 'Critical' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 18 AS n, 'Blanket delivery' AS title, 'Winter blankets were delivered to households staying in temporary shelters.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 19 AS n, 'Water pump repair' AS title, 'Technicians are repairing a broken pump. Until repairs finish, households lack drinking water.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 20 AS n, 'Sanitation inspection' AS title, 'The team inspected toilets and waste collection points at temporary shelters.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 21 AS n, 'Field team suspended' AS title, 'Unsafe road conditions forced the team to suspend field visits pending clearance.' AS body, 'Critical' AS severity, 'Suspended' AS reported_status
    UNION ALL
    SELECT 22 AS n, 'Baby care supplies' AS title, 'Families with infants requested diapers and essential hygiene items.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 23 AS n, 'Community assessment' AS title, 'Volunteers surveyed affected households and updated relief needs.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 24 AS n, 'Water storage containers' AS title, 'Clean containers are needed so families can store safe drinking water.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 25 AS n, 'Health awareness session' AS title, 'Medical staff provided guidance on handwashing and safe food storage.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 26 AS n, 'Shelter repairs' AS title, 'Workers assessed damaged structures and identified repairs needed.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 27 AS n, 'Emergency communication restored' AS title, 'Field teams restored telephone contact and resumed routine coordination.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 28 AS n, 'Warm clothing shortage' AS title, 'Children and older people need warm clothing as overnight temperatures fall.' AS body, 'Warning' AS severity, 'Needs Support' AS reported_status
    UNION ALL
    SELECT 29 AS n, 'Safe water supplies replenished' AS title, 'The latest delivery replenished drinking water supplies at the relief site.' AS body, 'Info' AS severity, 'Operational' AS reported_status
    UNION ALL
    SELECT 30 AS n, 'Daily field update' AS title, 'The field team completed its scheduled assessment and remains operational.' AS body, 'Info' AS severity, 'Operational' AS reported_status
)
SELECT p.n, t.team_id, t.location_id, t.user_id, p.title, p.body,
       TIMESTAMP(DATE_SUB(t.report_day, INTERVAL MOD(p.n, 7) DAY), MAKETIME(8 + MOD(p.n, 10), 0, 0)),
       p.severity, p.reported_status
FROM topics p
JOIN numbered t ON t.seq = MOD(p.n - 1, t.total_teams) + 1
ORDER BY p.n;
