-- Sample organizations and users. Figures and contact details are illustrative.
-- The IDs are fixed so the program seed can refer to these records.

START TRANSACTION;

INSERT INTO Organization
    (org_id, org_name, org_type, contact_email, contact_phone, head_office_city,
     approval_status, approved_by, approval_date) VALUES
    (1, 'National Disaster Management Authority', 'Government',
     'contact@ndma.example.test', '+92-51-0000001', 'Islamabad',
     'Pending', NULL, NULL),
    (2, 'Sindh Provincial Disaster Management Authority', 'Government',
     'contact@pdma-sindh.example.test', '+92-21-0000002', 'Karachi',
     'Pending', NULL, NULL),
    (3, 'Edhi Relief Foundation', 'NGO',
     'contact@edhi-relief.example.test', '+92-21-0000003', 'Karachi',
     'Pending', NULL, NULL),
    (4, 'North Valley Community Relief', 'NGO',
     'contact@north-valley.example.test', '+92-99-0000004', 'Gilgit',
     'Pending', NULL, NULL);

INSERT INTO GovernmentUnit (org_id, government_tier, parent_authority) VALUES
    (1, 'Federal', NULL),
    (2, 'Provincial', 'National Disaster Management Authority');

INSERT INTO NonGovernmentOrg
    (org_id, registration_number, registration_authority, is_international, focus_area)
VALUES
    (3, 'DEMO-NGO-001', 'Securities and Exchange Commission of Pakistan', FALSE, 'Multi-sector'),
    (4, 'DEMO-NGO-002', 'Social Welfare Department Gilgit-Baltistan', FALSE, 'Shelter');

-- Every sample account signs in with the password seismowatch-demo (see README).
-- Only its PBKDF2 hash is stored, in the same format app/security.py writes.
INSERT INTO SystemUser
    (user_id, org_id, full_name, email, password_hash, role, is_active, created_at) VALUES
    (1, NULL, 'SeismoWatch Demo Administrator', 'admin@example.test',
     'pbkdf2_sha256$600000$f3WQzyEat_3FP8r895cNEQ$pV6noWfyfEFHLNZsJ_QYrVp6VeqeqydYuNQU8v1k8q4',
     'Admin', TRUE, '2026-09-10 08:00:00'),
    (2, 1, 'NDMA Demo Coordinator', 'ndma.coordinator@example.test',
     'pbkdf2_sha256$600000$oMC7nztADzxi5p-XPFhBtg$u_Z1UpdyJxaE1LTxQb84K91RAwqonMptEpc_4beHxyo',
     'OrgCoordinator', TRUE, '2026-09-10 08:05:00'),
    (3, 2, 'Sindh PDMA Demo Coordinator', 'pdma.coordinator@example.test',
     'pbkdf2_sha256$600000$6WUqfbZbCq9KVTveRVxfxw$jOuInnbiAZ4sZ03o2qmYvyEXAf4wRHKtRg9xBWRewwU',
     'OrgCoordinator', TRUE, '2026-09-10 08:10:00'),
    (4, 3, 'Edhi Demo Coordinator', 'edhi.coordinator@example.test',
     'pbkdf2_sha256$600000$VcnS-SUdBB_ylJqimU71Zw$ipFdz-eR6_Eu-E1gz2307Qoit71WS47IxFvjun1waMI',
     'OrgCoordinator', TRUE, '2026-09-10 08:15:00'),
    (5, 4, 'North Valley Demo Coordinator', 'north-valley.coordinator@example.test',
     'pbkdf2_sha256$600000$q9RI64yQRZsqTWtZ7SEI5g$m7Kp-9a9odWaCCFFkJJmpCMhqGNozg3qmbbZJYpZWXA',
     'OrgCoordinator', TRUE, '2026-09-10 08:20:00'),
    -- Field officers for the three approved organizations. Incident reports
    -- (68_seed_incidents.sql) are filed by these users.
    (6, 1, 'NDMA Demo Field Officer', 'ndma.officer@example.test',
     'pbkdf2_sha256$600000$4qwxnReOu-uPSCTtSWbbLg$7B-i5bXRh9Xtn2zCrOWOr9MpkOGp5jO4VL6oCihV00A',
     'FieldOfficer', TRUE, '2026-09-10 08:25:00'),
    (7, 2, 'Sindh PDMA Demo Field Officer', 'pdma.officer@example.test',
     'pbkdf2_sha256$600000$al8s0GYmw3UdPuOlowyKCg$M3P-ZRjkoTRnisYeq-aoxjMR7Mg1a8J8s8QdoXl4CkA',
     'FieldOfficer', TRUE, '2026-09-10 08:30:00'),
    (8, 3, 'Edhi Demo Field Officer', 'edhi.officer@example.test',
     'pbkdf2_sha256$600000$hdQFfMEMseAGZBjTa8dn0w$Tbjqq-J0puSITrJfDLgW_Qh9fMSTKEikRQXHKOyEem4',
     'FieldOfficer', TRUE, '2026-09-10 08:35:00');

UPDATE Organization
   SET approval_status = 'Approved',
       approved_by = 1,
       approval_date = '2026-09-10 09:00:00'
 WHERE org_id IN (1, 2, 3);

COMMIT;
