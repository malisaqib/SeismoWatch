-- needs: Disaster
-- Sample relief programs and organization enrollments.
-- The IDs are fixed so later sample files can refer to these records.

INSERT INTO ReliefProgram
    (program_id, disaster_id, created_by, program_name, objectives, summary,
     start_date, end_date, closeout_date, status, embedded_at) VALUES
    (1, 2, 1, 'Harnai Emergency Relief',
     'Provide urgent shelter, food and essential supplies to affected households.',
     'Active response program for Harnai and nearby affected locations.',
     '2026-09-10', '2027-03-31', NULL, 'Active', NULL),
    (2, 3, 1, 'Gojal Recovery Essentials',
     'Support communities restoring access to essential supplies after the glacial flood.',
     'Recovery program for affected communities in Gojal.',
     '2026-07-02', '2026-12-31', NULL, 'Active', NULL),
    (3, 2, 1, 'Harnai Long-term Recovery Planning',
     'Prepare longer-term assistance for communities affected by the earthquake.',
     'Planning-stage program reserved for recovery activities.',
     '2026-10-01', '2027-06-30', NULL, 'Planning', NULL);

INSERT INTO ProgramEnrollment
    (enrollment_id, program_id, org_id, enrolled_date, enrollment_status) VALUES
    (1, 1, 1, '2026-09-10', 'Active'),
    (2, 1, 3, '2026-09-11', 'Active'),
    (3, 2, 2, '2026-07-03', 'Active'),
    (4, 2, 3, '2026-07-04', 'Active');
