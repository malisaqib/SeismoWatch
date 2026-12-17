-- needs: ReliefProgram, ProgramEnrollment, FieldTeam, Beneficiary, AidDistribution
-- DisasterImpactSummary (FR-R05, FR-D09).
-- Each total has its own subquery. Joining these tables together would repeat
-- rows and multiply the sums.

CREATE VIEW DisasterImpactSummary AS
SELECT
    d.disaster_id,
    d.disaster_name,
    dt.type_name AS disaster_type,
    d.severity_level,
    d.status,
    d.declaration_date,
    (SELECT COALESCE(SUM(dl.affected_population), 0)
       FROM DisasterLocation dl
      WHERE dl.disaster_id = d.disaster_id) AS affected_population,
    (SELECT COUNT(*)
       FROM DisasterLocation dl
      WHERE dl.disaster_id = d.disaster_id) AS location_count,
    (SELECT COUNT(*)
       FROM ReliefCamp rc
       JOIN DisasterLocation dl ON dl.location_id = rc.location_id
      WHERE dl.disaster_id = d.disaster_id) AS camp_count,
    (SELECT COUNT(*)
       FROM Beneficiary b
       JOIN DisasterLocation dl ON dl.location_id = b.location_id
      WHERE dl.disaster_id = d.disaster_id) AS registered_households,
    (SELECT COALESCE(SUM(b.family_size), 0)
       FROM Beneficiary b
       JOIN DisasterLocation dl ON dl.location_id = b.location_id
      WHERE dl.disaster_id = d.disaster_id) AS registered_people,
    (SELECT COALESCE(SUM(ad.quantity_distributed), 0)
       FROM AidDistribution ad
       JOIN ReliefProgram rp ON rp.program_id = ad.program_id
      WHERE rp.disaster_id = d.disaster_id) AS units_distributed,
    (SELECT COUNT(DISTINCT pe.org_id)
       FROM ProgramEnrollment pe
       JOIN ReliefProgram rp ON rp.program_id = pe.program_id
      WHERE rp.disaster_id = d.disaster_id
        AND pe.enrollment_status = 'Active') AS active_organizations,
    (SELECT COUNT(*)
       FROM FieldTeam ft
       JOIN ReliefProgram rp ON rp.program_id = ft.program_id
      WHERE rp.disaster_id = d.disaster_id
        AND ft.team_status = 'Active') AS active_field_teams
FROM Disaster d
JOIN DisasterType dt ON dt.disaster_type_id = d.disaster_type_id;
