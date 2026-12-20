-- needs: Organization, GovernmentUnit, NonGovernmentOrg, SystemUser, Disaster, DisasterLocation, ReliefCamp, AuditLog, ReliefProgram, ProgramEnrollment, Product, OrgInventory, ResourceRequirement, Commitment, Fulfillment, FieldTeam, Beneficiary, AidDistribution
-- More sample data, so every table has at least 10 rows.
-- Names, figures and contact details are illustrative, not official.
--
-- This file runs after 61 to 68 and only adds new records. It leaves the
-- records those files create unchanged, because the tests check them.
-- Pledges, deliveries, enrollments and aid go through the same procedures
-- and triggers as the app, so every running total is worked out by MySQL.

-- Audit entries written by trigger T2 below are recorded as the admin.
SET @app_user_id = 1;

START TRANSACTION;

-- ---------------------------------------------------------------------------
-- Organizations: 10 government units and 10 NGOs in total.
-- ---------------------------------------------------------------------------
INSERT INTO Organization
    (org_id, org_name, org_type, contact_email, contact_phone, head_office_city,
     approval_status, approved_by, approval_date) VALUES
    (5,  'Punjab Provincial Disaster Management Authority', 'Government',
     'contact@pdma-punjab.example.test', '+92-42-0000005', 'Lahore', 'Pending', NULL, NULL),
    (6,  'Balochistan Provincial Disaster Management Authority', 'Government',
     'contact@pdma-balochistan.example.test', '+92-81-0000006', 'Quetta', 'Pending', NULL, NULL),
    (7,  'Khyber Pakhtunkhwa Provincial Disaster Management Authority', 'Government',
     'contact@pdma-kp.example.test', '+92-91-0000007', 'Peshawar', 'Pending', NULL, NULL),
    (8,  'Gilgit-Baltistan Disaster Management Authority', 'Government',
     'contact@gbdma.example.test', '+92-5811-000008', 'Gilgit', 'Pending', NULL, NULL),
    (9,  'AJK State Disaster Management Authority', 'Government',
     'contact@sdma-ajk.example.test', '+92-5822-000009', 'Muzaffarabad', 'Pending', NULL, NULL),
    (10, 'District Administration Harnai', 'Government',
     'contact@harnai-district.example.test', '+92-833-0000010', 'Harnai', 'Pending', NULL, NULL),
    (11, 'District Administration Tharparkar', 'Government',
     'contact@tharparkar-district.example.test', '+92-232-0000011', 'Mithi', 'Pending', NULL, NULL),
    (12, 'Provincial Rescue Service Punjab', 'Government',
     'contact@rescue-punjab.example.test', '+92-42-0000012', 'Lahore', 'Pending', NULL, NULL),
    (13, 'Indus Health Volunteers', 'NGO',
     'contact@indus-health.example.test', '+92-22-0000013', 'Hyderabad', 'Pending', NULL, NULL),
    (14, 'Crescent Community Food Bank', 'NGO',
     'contact@crescent-food.example.test', '+92-42-0000014', 'Lahore', 'Pending', NULL, NULL),
    (15, 'Safe Shelter Trust', 'NGO',
     'contact@safe-shelter.example.test', '+92-51-0000015', 'Islamabad', 'Pending', NULL, NULL),
    (16, 'Clean Water Alliance Pakistan', 'NGO',
     'contact@clean-water.example.test', '+92-21-0000016', 'Karachi', 'Pending', NULL, NULL),
    (17, 'Karakoram Logistics Network', 'NGO',
     'contact@karakoram-logistics.example.test', '+92-5811-000017', 'Gilgit', 'Pending', NULL, NULL),
    (18, 'Hope Across Borders', 'NGO',
     'contact@hope-across-borders.example.test', '+92-51-0000018', 'Islamabad', 'Pending', NULL, NULL),
    (19, 'Thar Rural Support Society', 'NGO',
     'contact@thar-rural.example.test', '+92-232-0000019', 'Mithi', 'Pending', NULL, NULL),
    (20, 'Neelum Valley Youth Relief', 'NGO',
     'contact@neelum-youth.example.test', '+92-5821-000020', 'Athmuqam', 'Pending', NULL, NULL);

INSERT INTO GovernmentUnit (org_id, government_tier, parent_authority) VALUES
    (5,  'Provincial', 'National Disaster Management Authority'),
    (6,  'Provincial', 'National Disaster Management Authority'),
    (7,  'Provincial', 'National Disaster Management Authority'),
    (8,  'Provincial', 'National Disaster Management Authority'),
    (9,  'Provincial', 'National Disaster Management Authority'),
    (10, 'District',   'Balochistan Provincial Disaster Management Authority'),
    (11, 'District',   'Sindh Provincial Disaster Management Authority'),
    (12, 'Provincial', 'Punjab Provincial Disaster Management Authority');

INSERT INTO NonGovernmentOrg
    (org_id, registration_number, registration_authority, is_international, focus_area)
VALUES
    (13, 'DEMO-NGO-013', 'Securities and Exchange Commission of Pakistan', FALSE, 'Medical'),
    (14, 'DEMO-NGO-014', 'Punjab Charity Commission', FALSE, 'Food'),
    (15, 'DEMO-NGO-015', 'Securities and Exchange Commission of Pakistan', FALSE, 'Shelter'),
    (16, 'DEMO-NGO-016', 'Sindh Social Welfare Department', FALSE, 'WASH'),
    (17, 'DEMO-NGO-017', 'Social Welfare Department Gilgit-Baltistan', FALSE, 'Logistics'),
    (18, 'DEMO-NGO-018', 'Ministry of Interior (INGO registration)', TRUE, 'Multi-sector'),
    (19, 'DEMO-NGO-019', 'Sindh Social Welfare Department', FALSE, 'Multi-sector'),
    (20, 'DEMO-NGO-020', 'AJK Social Welfare Department', FALSE, 'Shelter');

-- Every sample account signs in with the password seismowatch-demo.
INSERT INTO SystemUser
    (user_id, org_id, full_name, email, password_hash, role, is_active, created_at) VALUES
    (9,  5,  'Punjab PDMA Demo Coordinator', 'pdma-punjab.coordinator@example.test',
     'pbkdf2_sha256$600000$PgPf-Rj1xRzXbhOYvAoHfg$2yXs_Dt7KqmmIKnVQEeihLZgIIe5TwNgNNKLmsApy-k',
     'OrgCoordinator', TRUE, '2026-09-11 09:00:00'),
    (10, 6,  'Balochistan PDMA Demo Coordinator', 'pdma-balochistan.coordinator@example.test',
     'pbkdf2_sha256$600000$Jobuoe99E8ADdbXLX6vPuw$ERlkmtSaxxgyH2mb_TNjojalFXBMCdj8nFnQern2uLk',
     'OrgCoordinator', TRUE, '2026-09-11 09:05:00'),
    (11, 7,  'KP PDMA Demo Coordinator', 'pdma-kp.coordinator@example.test',
     'pbkdf2_sha256$600000$lTacb2iTgrjUHt2EgCkGgw$5ECyPBbrTqT8rERo9hIWHM0uuU57afTCBA_QpwG6ze8',
     'OrgCoordinator', TRUE, '2026-09-11 09:10:00'),
    (12, 9,  'AJK SDMA Demo Coordinator', 'sdma-ajk.coordinator@example.test',
     'pbkdf2_sha256$600000$g3pY0ds0WZsjk7TlgskEGg$bQQofI3AKgO7SDPELNESixWuKApqe_bDnCmGIiRlUas',
     'OrgCoordinator', TRUE, '2026-09-11 09:15:00'),
    (13, 13, 'Indus Health Demo Coordinator', 'indus-health.coordinator@example.test',
     'pbkdf2_sha256$600000$lBPNapftjSbYJGZSOZ7iSg$zu0lL7D1K0Jnb7q4C_CuC6nXVeBkpjYgaxMZeb__eXg',
     'OrgCoordinator', TRUE, '2026-09-11 09:20:00'),
    (14, 14, 'Crescent Food Bank Demo Coordinator', 'crescent-food.coordinator@example.test',
     'pbkdf2_sha256$600000$vvk-Ot7QJV2tA6lA0GBZSg$kDstvlfJUwg3-RccukqHtjdSTjMS7KVHP30YzYU22YU',
     'OrgCoordinator', TRUE, '2026-09-11 09:25:00'),
    (15, 15, 'Safe Shelter Demo Coordinator', 'safe-shelter.coordinator@example.test',
     'pbkdf2_sha256$600000$D7KWeVbYpXSpd9OsBTlcSg$fdZH4BGLnxSkA-YpSNsoYO54Jk0ZSgbEUbKU41eTV3E',
     'OrgCoordinator', TRUE, '2026-09-11 09:30:00'),
    (16, 16, 'Clean Water Alliance Demo Coordinator', 'clean-water.coordinator@example.test',
     'pbkdf2_sha256$600000$u_L806qY-NZhFlYfPJ14QA$G7ofVc_aexUaVSgwNzHX0wwn7-Fcw5IqEW8970LBwEo',
     'OrgCoordinator', TRUE, '2026-09-11 09:35:00'),
    (17, 18, 'Hope Across Borders Demo Coordinator', 'hope-across-borders.coordinator@example.test',
     'pbkdf2_sha256$600000$jQStq19U8sZT6Qs2GQiDiQ$9zrhevU61Pj_JYjZnmHC_NLlCsm81BOP5Ah5tbk_aRQ',
     'OrgCoordinator', TRUE, '2026-09-11 09:40:00'),
    (18, 16, 'Clean Water Alliance Demo Field Officer', 'clean-water.officer@example.test',
     'pbkdf2_sha256$600000$b5KpCziiocQA43pbIdspeQ$XL1PATvNhthXs1XCvlLVmM7dUTHihpqnEnHrUt7Lvec',
     'FieldOfficer', TRUE, '2026-09-11 09:45:00');

-- The admin reviews the new registrations: most are approved, one stays
-- pending, one is rejected and one is suspended.
UPDATE Organization
   SET approval_status = 'Approved', approved_by = 1, approval_date = '2026-09-11 10:00:00'
 WHERE org_id IN (5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 20);
UPDATE Organization
   SET approval_status = 'Rejected', approved_by = 1, approval_date = '2026-09-11 10:05:00'
 WHERE org_id = 19;
UPDATE Organization
   SET approval_status = 'Suspended'
 WHERE org_id = 20;

COMMIT;

-- ---------------------------------------------------------------------------
-- Disaster types, disasters, locations and camps.
-- ---------------------------------------------------------------------------
INSERT INTO DisasterType (disaster_type_id, type_name, description) VALUES
    (8,  'Urban Flooding', 'Drains overflow in a city after heavy rain'),
    (9,  'Snowstorm', 'Heavy snow and avalanches that cut off mountain valleys'),
    (10, 'Forest Fire', 'Fire spreading through forest and hill areas');

-- Each disaster starts as it was first declared. The updates below move it
-- to its current state, and trigger T2 records every step in AuditLog.
INSERT INTO Disaster
    (disaster_id, disaster_type_id, disaster_name, severity_level, declaration_date,
     projected_end_date, actual_end_date, status, description) VALUES
    (4,  8, 'Karachi Monsoon Urban Flooding', 'Medium', '2026-08-14', '2026-09-30', NULL, 'Active',
     'Flooded roads and homes in low-lying parts of Karachi after monsoon rain'),
    (5,  1, 'Swat River Flash Flood', 'High', '2026-07-15', '2027-01-31', NULL, 'Active',
     'Flash flood that washed away houses, bridges and shops along the Swat river'),
    (6,  3, 'Tharparkar Drought', 'Medium', '2026-03-01', '2027-02-28', NULL, 'Active',
     'Failed rains leaving villages short of drinking water, fodder and food'),
    (7,  4, 'Makran Coast Cyclone', 'High', '2026-06-05', '2026-12-31', NULL, 'Active',
     'Cyclone that damaged fishing boats and homes along the Makran coast'),
    (8,  5, 'Neelum Valley Landslides', 'Low', '2026-08-02', '2027-01-15', NULL, 'Active',
     'Landslides that blocked the valley road and damaged houses on the slopes'),
    (9,  9, 'Chitral Snowstorm and Avalanches', 'High', '2026-02-10', '2026-04-30', NULL, 'Active',
     'Heavy snow and avalanches that cut off villages in Upper Chitral'),
    (10, 7, 'Jacobabad Heatwave', 'Critical', '2026-05-20', '2026-06-30', NULL, 'Active',
     'Temperatures above 50 degrees for over a week in upper Sindh');

INSERT INTO DisasterLocation
    (location_id, disaster_id, province, district, tehsil, affected_population,
     latitude, longitude, location_status) VALUES
    (7,  4,  'Sindh', 'Karachi East', 'Gulshan-e-Iqbal', 180000, 24.920000, 67.090000, 'Cleared'),
    (8,  5,  'KP', 'Swat', 'Bahrain', 54000, 35.200000, 72.550000, 'Active'),
    (9,  6,  'Sindh', 'Tharparkar', 'Mithi', 220000, 24.740000, 69.800000, 'Active'),
    (10, 6,  'Sindh', 'Tharparkar', 'Chachro', 160000, 25.110000, 70.250000, 'Active'),
    (11, 7,  'Balochistan', 'Gwadar', 'Pasni', 47000, 25.260000, 63.470000, 'Active'),
    (12, 8,  'AJK', 'Neelum', 'Athmuqam', 26000, 34.580000, 73.900000, 'Active'),
    (13, 9,  'KP', 'Upper Chitral', 'Mastuj', 9000, 36.280000, 72.520000, 'Cleared'),
    (14, 10, 'Sindh', 'Jacobabad', 'Jacobabad', 95000, 28.280000, 68.440000, 'Cleared');

INSERT INTO ReliefCamp (location_id, camp_no, camp_name, capacity, camp_status) VALUES
    (7,  1, 'Gulshan Sports Complex', 1500, 'Closed'),
    (8,  1, 'Bahrain Government Boys School', 400, 'Open'),
    (8,  2, 'Bahrain Bazaar Community Hall', 250, 'Full'),
    (9,  1, 'Mithi Government College', 1200, 'Open'),
    (10, 1, 'Chachro Health Centre Grounds', 600, 'Open'),
    (11, 1, 'Pasni Harbour Shelter', 500, 'Open'),
    (12, 1, 'Athmuqam Boys High School', 300, 'Open'),
    (13, 1, 'Mastuj Fort Hall', 150, 'Closed');

-- Changes over time. Each one that touches severity or status adds an audit entry.
UPDATE Disaster SET severity_level = 'High' WHERE disaster_id = 4;
UPDATE Disaster SET status = 'Recovery' WHERE disaster_id = 4;
UPDATE Disaster SET status = 'Closed', actual_end_date = '2026-09-25' WHERE disaster_id = 4;
UPDATE Disaster SET severity_level = 'Critical' WHERE disaster_id = 5;
UPDATE Disaster SET severity_level = 'High', status = 'Recovery' WHERE disaster_id = 5;
UPDATE Disaster SET severity_level = 'High' WHERE disaster_id = 6;
UPDATE Disaster SET status = 'Recovery' WHERE disaster_id = 7;
UPDATE Disaster SET severity_level = 'Medium' WHERE disaster_id = 8;
UPDATE Disaster SET status = 'Recovery' WHERE disaster_id = 9;
UPDATE Disaster SET status = 'Closed', actual_end_date = '2026-04-20' WHERE disaster_id = 9;
UPDATE Disaster SET severity_level = 'High' WHERE disaster_id = 10;
UPDATE Disaster SET status = 'Closed', actual_end_date = '2026-06-25' WHERE disaster_id = 10;

-- ---------------------------------------------------------------------------
-- Relief programs. Closed ones get their closeout date from the program
-- closeout trigger unless one is given.
-- ---------------------------------------------------------------------------
INSERT INTO ReliefProgram
    (program_id, disaster_id, created_by, program_name, objectives, summary,
     start_date, end_date, closeout_date, status, embedded_at) VALUES
    (4, 4, 1, 'Karachi Urban Flood Response',
     'Pump out flooded streets and give food and hygiene kits to affected families.',
     'Short response program for flooded neighbourhoods of Karachi East.',
     '2026-08-14', '2026-10-15', '2026-09-28', 'Closed', NULL),
    (5, 5, 1, 'Swat Flash Flood Relief',
     'Provide food, tents and first aid to families who lost their homes along the river.',
     'Active relief program for Bahrain tehsil in Swat.',
     '2026-07-16', '2027-01-31', NULL, 'Active', NULL),
    (6, 6, 1, 'Thar Drought Water and Food Support',
     'Deliver safe drinking water, flour and oral rehydration salts to drought-hit villages.',
     'Active program for Mithi and Chachro in Tharparkar.',
     '2026-03-05', '2027-02-28', NULL, 'Active', NULL),
    (7, 7, 1, 'Makran Coast Cyclone Recovery',
     'Shelter fishing families whose homes were damaged and restore hygiene supplies.',
     'Recovery program for Pasni on the Makran coast.',
     '2026-06-06', '2026-12-31', NULL, 'Active', NULL),
    (8, 8, 1, 'Neelum Landslide Shelter Program',
     'Give tents and winter blankets to households whose houses are unsafe.',
     'Active shelter program for Athmuqam in the Neelum valley.',
     '2026-08-03', '2027-01-15', NULL, 'Active', NULL),
    (9, 9, 1, 'Chitral Avalanche Response',
     'Reach cut-off villages with food and blankets until the road reopened.',
     'Closed winter response program for Upper Chitral.',
     '2026-02-11', '2026-04-30', '2026-04-25', 'Closed', NULL),
    (10, 10, 1, 'Jacobabad Heat Relief',
     'Run cooling points and hand out water and oral rehydration salts.',
     'Closed heatwave program for Jacobabad city.',
     '2026-05-21', '2026-06-30', '2026-06-28', 'Closed', NULL);

-- Enrollments in closed programs are history, so they are inserted directly.
INSERT INTO ProgramEnrollment
    (program_id, org_id, enrolled_date, enrollment_status) VALUES
    (4,  16, '2026-08-15', 'Active'),
    (4,  14, '2026-08-15', 'Active'),
    (9,  7,  '2026-02-11', 'Active'),
    (9,  17, '2026-02-12', 'Withdrawn'),
    (10, 11, '2026-05-21', 'Active'),
    (10, 18, '2026-05-22', 'Active');

-- Active programs: organizations join through SP1, like they do in the app.
CALL RegisterOrganizationForProgram(7,  5);
CALL RegisterOrganizationForProgram(13, 5);
CALL RegisterOrganizationForProgram(15, 5);
CALL RegisterOrganizationForProgram(11, 6);
CALL RegisterOrganizationForProgram(14, 6);
CALL RegisterOrganizationForProgram(16, 6);
CALL RegisterOrganizationForProgram(6,  7);
CALL RegisterOrganizationForProgram(16, 7);
CALL RegisterOrganizationForProgram(18, 7);
CALL RegisterOrganizationForProgram(9,  8);
CALL RegisterOrganizationForProgram(15, 8);
CALL RegisterOrganizationForProgram(17, 8);

-- ---------------------------------------------------------------------------
-- Products, stock and needs.
-- ---------------------------------------------------------------------------
INSERT INTO Product
    (product_id, product_name, category, unit_of_measure,
     redistribution_interval_days, is_active) VALUES
    (7,  'Hygiene Kit', 'WASH', 'kits', 30, TRUE),
    (8,  'First Aid Kit', 'Medicine', 'kits', 60, TRUE),
    (9,  'Wheat Flour Bag (20 kg)', 'Food', 'bags', 15, TRUE),
    (10, 'Jerry Can (20 litres)', 'WASH', 'units', 180, TRUE);

-- Stock for every approved organization and active product that has none yet.
INSERT INTO OrgInventory (org_id, product_id, quantity_available, last_updated)
SELECT o.org_id, p.product_id,
       100 + (o.org_id * 25) + (p.product_id * 5),
       '2026-09-11 11:00:00'
FROM Organization o
JOIN Product p ON p.is_active = TRUE
WHERE o.approval_status = 'Approved'
  AND NOT EXISTS (
      SELECT 1 FROM OrgInventory i
       WHERE i.org_id = o.org_id AND i.product_id = p.product_id
  );

INSERT INTO ResourceRequirement
    (requirement_id, program_id, location_id, product_id, quantity_required,
     priority, needed_by_date) VALUES
    (7,  5, 8,  1,  300, 'Critical', DATE_ADD(CURRENT_DATE, INTERVAL 14 DAY)),
    (8,  5, 8,  3,  120, 'Critical', DATE_ADD(CURRENT_DATE, INTERVAL 10 DAY)),
    (9,  5, 8,  8,   60, 'High',     DATE_ADD(CURRENT_DATE, INTERVAL 21 DAY)),
    (10, 6, 9,  4,  400, 'Critical', DATE_ADD(CURRENT_DATE, INTERVAL 7 DAY)),
    (11, 6, 9,  9,  500, 'High',     DATE_ADD(CURRENT_DATE, INTERVAL 20 DAY)),
    (12, 6, 10, 10, 250, 'High',     DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY)),
    (13, 6, 10, 2,  150, 'Medium',   DATE_ADD(CURRENT_DATE, INTERVAL 25 DAY)),
    (14, 7, 11, 3,   90, 'High',     DATE_ADD(CURRENT_DATE, INTERVAL 18 DAY)),
    (15, 7, 11, 7,  200, 'Medium',   DATE_ADD(CURRENT_DATE, INTERVAL 28 DAY)),
    (16, 8, 12, 5,  150, 'High',     DATE_ADD(CURRENT_DATE, INTERVAL 12 DAY)),
    (17, 8, 12, 3,   60, 'Critical', DATE_ADD(CURRENT_DATE, INTERVAL 9 DAY));

-- ---------------------------------------------------------------------------
-- Pledges through SP2, deliveries through triggers T3 and T1.
-- Commitments 6 to 17, in the order below.
-- ---------------------------------------------------------------------------
CALL CommitToRequirement(13, 7,  150, DATE_ADD(CURRENT_DATE, INTERVAL 7 DAY));   -- 6
CALL CommitToRequirement(15, 8,  120, DATE_ADD(CURRENT_DATE, INTERVAL 5 DAY));   -- 7
CALL CommitToRequirement(13, 9,   60, DATE_ADD(CURRENT_DATE, INTERVAL 10 DAY));  -- 8
CALL CommitToRequirement(16, 10, 300, DATE_ADD(CURRENT_DATE, INTERVAL 5 DAY));   -- 9
CALL CommitToRequirement(14, 11, 250, DATE_ADD(CURRENT_DATE, INTERVAL 10 DAY));  -- 10
CALL CommitToRequirement(11, 12, 100, DATE_ADD(CURRENT_DATE, INTERVAL 14 DAY));  -- 11
CALL CommitToRequirement(16, 13,  80, DATE_ADD(CURRENT_DATE, INTERVAL 12 DAY));  -- 12
CALL CommitToRequirement(18, 14,  90, DATE_ADD(CURRENT_DATE, INTERVAL 9 DAY));   -- 13
CALL CommitToRequirement(6,  15, 100, DATE_ADD(CURRENT_DATE, INTERVAL 14 DAY));  -- 14
CALL CommitToRequirement(15, 16, 100, DATE_ADD(CURRENT_DATE, INTERVAL 6 DAY));   -- 15
CALL CommitToRequirement(17, 17,  40, DATE_ADD(CURRENT_DATE, INTERVAL 6 DAY));   -- 16
CALL CommitToRequirement(9,  16,  30, DATE_ADD(CURRENT_DATE, INTERVAL 8 DAY));   -- 17

-- AJK SDMA could not send its blankets: the pledge is cancelled and the
-- 30 sets go back into its stock.
CALL CancelCommitment(17);

INSERT INTO Fulfillment
    (commitment_id, verified_by, quantity_delivered, delivery_date, delivery_method, verified_at)
VALUES
    (6,  13,   100, CURRENT_DATE, 'Direct',        CURRENT_TIMESTAMP),
    (6,  NULL,  50, CURRENT_DATE, 'At Camp',       NULL),
    (7,  1,    120, CURRENT_DATE, 'Via Warehouse', CURRENT_TIMESTAMP),
    (8,  13,    30, CURRENT_DATE, 'Direct',        CURRENT_TIMESTAMP),
    (9,  18,   200, CURRENT_DATE, 'Via Warehouse', CURRENT_TIMESTAMP),
    (9,  18,   100, CURRENT_DATE, 'Direct',        CURRENT_TIMESTAMP),
    (10, 14,   250, CURRENT_DATE, 'At Camp',       CURRENT_TIMESTAMP),
    (11, 1,     40, CURRENT_DATE, 'Direct',        CURRENT_TIMESTAMP),
    (13, 17,    60, CURRENT_DATE, 'At Camp',       CURRENT_TIMESTAMP),
    (14, 10,   100, CURRENT_DATE, 'Direct',        CURRENT_TIMESTAMP),
    (15, NULL,  70, CURRENT_DATE, 'Via Warehouse', NULL);

-- ---------------------------------------------------------------------------
-- Field teams, households and aid.
-- ---------------------------------------------------------------------------
INSERT INTO FieldTeam
    (team_id, org_id, program_id, location_id, team_name, leader_name, leader_phone,
     headcount, deployment_date, withdrawal_date, team_status) VALUES
    (6,  7,  5,  8,  'KP PDMA Swat Rescue Team', 'Fazal Rabbi', '+92-300-0000006',
     12, '2026-07-16', NULL, 'Active'),
    (7,  13, 5,  8,  'Indus Health Swat Medical Camp', 'Ayesha Khattak', '+92-300-0000007',
     6, '2026-07-18', NULL, 'Active'),
    (8,  16, 6,  9,  'Clean Water Alliance Mithi Team', 'Ramesh Kumar', '+92-300-0000008',
     9, '2026-03-10', NULL, 'Active'),
    (9,  14, 6,  10, 'Crescent Food Bank Chachro Team', 'Sadia Memon', '+92-300-0000009',
     7, '2026-03-12', NULL, 'Active'),
    (10, 18, 7,  11, 'Hope Across Borders Pasni Team', 'Naveed Baloch', '+92-300-0000010',
     8, '2026-06-08', NULL, 'Active'),
    (11, 15, 8,  12, 'Safe Shelter Neelum Team', 'Asim Mughal', '+92-300-0000011',
     5, '2026-08-05', NULL, 'Active'),
    (12, 7,  9,  13, 'KP PDMA Chitral Winter Team', 'Shahid Ali', '+92-300-0000012',
     10, '2026-02-11', '2026-04-22', 'Withdrawn'),
    (13, 18, 10, 14, 'Hope Across Borders Jacobabad Cooling Team', 'Farah Soomro', '+92-300-0000013',
     6, '2026-05-22', '2026-06-28', 'Withdrawn');

INSERT INTO Beneficiary
    (beneficiary_id, head_cnic, location_id, camp_no, head_name, contact_number,
     family_size, vulnerable_members, origin_village, origin_tehsil, origin_district,
     displacement_status, registration_date) VALUES
    (11, '1560212345671', 8,  1,    'Gul Rehman',    '+92-300-1000011', 8, 3, 'Kalam',     'Bahrain',  'Swat',       'Displaced',           '2026-07-18'),
    (12, NULL,            8,  NULL, 'Bakht Zada',    '+92-300-1000012', 6, 1, 'Bahrain',   'Bahrain',  'Swat',       'Sheltering in place', '2026-07-19'),
    (13, '4410312345673', 9,  1,    'Kesu Mal',      '+92-300-1000013', 7, 2, 'Islamkot',  'Mithi',    'Tharparkar', 'Displaced',           '2026-03-11'),
    (14, NULL,            10, 1,    'Mai Bhagi',     '+92-300-1000014', 5, 2, 'Chachro',   'Chachro',  'Tharparkar', 'Displaced',           '2026-03-13'),
    (15, '5220112345675', 11, 1,    'Abdul Ghani',   '+92-300-1000015', 9, 2, 'Pasni',     'Pasni',    'Gwadar',     'Displaced',           '2026-06-09'),
    (16, '8210112345676', 12, 1,    'Rukhsana Bibi', '+92-300-1000016', 4, 1, 'Kel',       'Athmuqam', 'Neelum',     'Displaced',           '2026-08-06');

-- Aid through SP3: household, program, product, organization, team, quantity, date, notes.
CALL RecordAidDistribution(11, 5, 1, 13, 7,  1, DATE_SUB(CURRENT_DATE, INTERVAL 4 DAY), NULL);
CALL RecordAidDistribution(11, 5, 8, 13, 7,  1, DATE_SUB(CURRENT_DATE, INTERVAL 4 DAY), 'Given at the medical camp');
CALL RecordAidDistribution(12, 5, 3, 7,  6,  1, DATE_SUB(CURRENT_DATE, INTERVAL 9 DAY), NULL);
CALL RecordAidDistribution(13, 6, 4, 16, 8,  2, DATE_SUB(CURRENT_DATE, INTERVAL 6 DAY), NULL);
CALL RecordAidDistribution(14, 6, 9, 14, 9,  1, DATE_SUB(CURRENT_DATE, INTERVAL 3 DAY), NULL);
CALL RecordAidDistribution(15, 7, 3, 18, 10, 1, DATE_SUB(CURRENT_DATE, INTERVAL 20 DAY), 'Tent for a fishing family');
CALL RecordAidDistribution(16, 8, 5, 15, 11, 2, DATE_SUB(CURRENT_DATE, INTERVAL 7 DAY), NULL);

SET @app_user_id = NULL;
