-- needs: FieldTeam, Beneficiary, AidDistribution, ReliefCamp, Product
-- Sample field teams, households and aid. Figures and names are illustrative.
-- Uses disasters 2 and 3, programs 1 and 2, locations 4 to 6 and the products
-- from 64_seed_requirements.sql. Aid goes in through SP3, like 66 uses SP2.

INSERT INTO FieldTeam
    (team_id, org_id, program_id, location_id, team_name, leader_name, leader_phone,
     headcount, deployment_date, withdrawal_date, team_status) VALUES
    (1, 1, 1, 4, 'NDMA Harnai Assessment Team', 'Imran Baloch', '+92-300-0000001',
     8, '2026-09-12', NULL, 'Active'),
    (2, 3, 1, 5, 'Edhi Ziarat Relief Team', 'Saima Kakar', '+92-300-0000002',
     6, '2026-09-14', NULL, 'Active'),
    (3, 3, 1, 4, 'Edhi Harnai Distribution Team', 'Tariq Mengal', '+92-300-0000003',
     10, '2026-09-13', NULL, 'Active'),
    (4, 2, 2, 6, 'Sindh PDMA Gojal Support Team', 'Bilal Hussain', '+92-300-0000004',
     5, '2026-07-05', NULL, 'Active'),
    (5, 3, 2, 6, 'Edhi Gojal Recovery Team', 'Nargis Khan', '+92-300-0000005',
     4, '2026-07-06', '2026-10-15', 'Withdrawn');

-- CNIC is 13 digits with no dashes. Households 3, 5 and 8 have none.
INSERT INTO Beneficiary
    (beneficiary_id, head_cnic, location_id, camp_no, head_name, contact_number,
     family_size, vulnerable_members, origin_village, origin_tehsil, origin_district,
     displacement_status, registration_date) VALUES
    (1,  '4230112345671', 4, 1,    'Abdul Rehman',   '+92-300-1000001', 7, 2, 'Sanjawi',   'Harnai', 'Harnai', 'Displaced',           '2026-09-12'),
    (2,  '4230112345672', 4, 1,    'Gul Bibi',       '+92-300-1000002', 5, 1, 'Khost',     'Harnai', 'Harnai', 'Displaced',           '2026-09-12'),
    (3,  NULL,            4, 2,    'Noor Muhammad',  '+92-300-1000003', 9, 3, 'Shahrig',   'Harnai', 'Harnai', 'Displaced',           '2026-09-13'),
    (4,  '4230112345674', 4, 2,    'Shamim Akhtar',  '+92-300-1000004', 6, 2, 'Nasak',     'Harnai', 'Harnai', 'Displaced',           '2026-09-13'),
    (5,  NULL,            4, NULL, 'Zubaida Khatoon','+92-300-1000005', 4, 1, 'Harnai',    'Harnai', 'Harnai', 'Sheltering in place', '2026-09-14'),
    (6,  '4230112345676', 5, 1,    'Rahim Dad',      '+92-300-1000006', 8, 2, 'Kach',      'Ziarat', 'Ziarat', 'Displaced',           '2026-09-15'),
    (7,  '4230112345677', 5, NULL, 'Hajra Bibi',     '+92-300-1000007', 3, 0, 'Ziarat',    'Ziarat', 'Ziarat', 'Returned',            '2026-09-16'),
    (8,  NULL,            5, 1,    'Muhammad Ali',   '+92-300-1000008', 5, 1, 'Sinjavi',   'Ziarat', 'Ziarat', 'Displaced',           '2026-09-16'),
    (9,  '7150112345679', 6, 1,    'Karim Shah',     '+92-300-1000009', 6, 1, 'Passu',     'Gojal',  'Hunza',  'Displaced',           '2026-07-06'),
    (10, '7150112345680', 6, NULL, 'Shireen Bano',   '+92-300-1000010', 4, 2, 'Hussaini',  'Gojal',  'Hunza',  'Sheltering in place', '2026-07-07');

-- Aid goes through SP3. Arguments: household, program, product, organization,
-- team (or NULL), quantity, date, notes. The same household gets product 1
-- again after the 30 day interval, so repeat aid appears in the history.
CALL RecordAidDistribution(1, 1, 1, 3, 3, 1, DATE_SUB(CURRENT_DATE, INTERVAL 40 DAY), 'First food pack');
CALL RecordAidDistribution(1, 1, 1, 3, 3, 1, DATE_SUB(CURRENT_DATE, INTERVAL 5 DAY),  'Second food pack');
CALL RecordAidDistribution(2, 1, 1, 3, 3, 1, DATE_SUB(CURRENT_DATE, INTERVAL 10 DAY), NULL);
CALL RecordAidDistribution(3, 1, 3, 3, 3, 1, DATE_SUB(CURRENT_DATE, INTERVAL 20 DAY), 'Tent for a large family');
CALL RecordAidDistribution(3, 1, 1, 1, 1, 1, DATE_SUB(CURRENT_DATE, INTERVAL 3 DAY),  NULL);
CALL RecordAidDistribution(4, 1, 2, 3, 3, 2, DATE_SUB(CURRENT_DATE, INTERVAL 2 DAY),  NULL);
CALL RecordAidDistribution(6, 1, 4, 3, 2, 1, DATE_SUB(CURRENT_DATE, INTERVAL 6 DAY),  NULL);
CALL RecordAidDistribution(6, 1, 5, 1, NULL, 1, DATE_SUB(CURRENT_DATE, INTERVAL 30 DAY), 'Handed out at the camp gate');
CALL RecordAidDistribution(9, 2, 1, 2, 4, 1, DATE_SUB(CURRENT_DATE, INTERVAL 12 DAY), NULL);
CALL RecordAidDistribution(10, 2, 6, 2, 4, 1, DATE_SUB(CURRENT_DATE, INTERVAL 8 DAY), NULL);
