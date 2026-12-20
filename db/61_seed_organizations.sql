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

-- These bcrypt hashes use random demo-only secrets; no plaintext credentials are stored.
INSERT INTO SystemUser
    (user_id, org_id, full_name, email, password_hash, role, is_active, created_at) VALUES
    (1, NULL, 'SeismoWatch Demo Administrator', 'admin@example.test',
     '$2b$12$mVi9uLIdz3x6r2/EgAUS.uGPi51gR8Rs2quu/Rc60aXe7WUNZPWIy',
     'Admin', TRUE, '2026-09-10 08:00:00'),
    (2, 1, 'NDMA Demo Coordinator', 'ndma.coordinator@example.test',
     '$2b$12$drnm7cxTB43f3e3fYFXtA.GAqhWR.wV/eueUZMJSff0RVy8cGtCG.',
     'OrgCoordinator', TRUE, '2026-09-10 08:05:00'),
    (3, 2, 'Sindh PDMA Demo Coordinator', 'pdma.coordinator@example.test',
     '$2b$12$WTyLKKLEpCjcaWYPxV2AxeCj8YqU5RUMd/yoGOVOeYYOkAvYrKw4i',
     'OrgCoordinator', TRUE, '2026-09-10 08:10:00'),
    (4, 3, 'Edhi Demo Coordinator', 'edhi.coordinator@example.test',
     '$2b$12$lsTdqr6t.tP0Ey0oNDUmhOqIJptkybNWvCeZrLQeRDUc36OMF.TqK',
     'OrgCoordinator', TRUE, '2026-09-10 08:15:00'),
    (5, 4, 'North Valley Demo Coordinator', 'north-valley.coordinator@example.test',
     '$2b$12$.kWO5RHVt20V/t6yRsqDGOHkh056dXqrYZn9h4O20LMF/tYXKRjLK',
     'OrgCoordinator', TRUE, '2026-09-10 08:20:00'),
    -- Field officers for the three approved organizations. Incident reports
    -- (68_seed_incidents.sql) are filed by these users.
    (6, 1, 'NDMA Demo Field Officer', 'ndma.officer@example.test',
     '$2b$12$9a5h7aAZXrBdzpIT5sldWOwoFxTEXVItVhPssdmOMsbEgQlR.mIsi',
     'FieldOfficer', TRUE, '2026-09-10 08:25:00'),
    (7, 2, 'Sindh PDMA Demo Field Officer', 'pdma.officer@example.test',
     '$2b$12$A.DHjxMFKwOo1C7Y.qKn9.Cg0e/e1FS.SSFdyZXMQ7vqFgIJHJgfC',
     'FieldOfficer', TRUE, '2026-09-10 08:30:00'),
    (8, 3, 'Edhi Demo Field Officer', 'edhi.officer@example.test',
     '$2b$12$oX/rDOMxNU6FKpiPxMhvruRiU7groPcPow9i7Shpq.4Zb7ySL.E3y',
     'FieldOfficer', TRUE, '2026-09-10 08:35:00');

UPDATE Organization
   SET approval_status = 'Approved',
       approved_by = 1,
       approval_date = '2026-09-10 09:00:00'
 WHERE org_id IN (1, 2, 3);

COMMIT;
