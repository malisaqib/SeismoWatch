-- needs: ReliefProgram, DisasterLocation, Product, ResourceRequirement
-- Sample products and resource requirements. Figures are illustrative.
-- Running totals start at 0; CommitToRequirement and T1 maintain them in 66_seed_commitments.sql.

INSERT INTO Product
    (product_id, product_name, category, unit_of_measure,
     redistribution_interval_days, is_active) VALUES
    (1, 'Family Food Pack', 'Food', 'packs', 30, TRUE),
    (2, 'Oral Rehydration Salts', 'Medicine', 'boxes', 7, TRUE),
    (3, 'Emergency Shelter Tent', 'Shelter', 'tents', 180, TRUE),
    (4, 'Water Purification Tablets', 'WASH', 'kits', 14, TRUE),
    (5, 'Thermal Blanket Set', 'Non-Food Item', 'sets', 90, TRUE),
    (6, 'Portable Solar Lantern', 'Equipment', 'units', 180, TRUE);

INSERT INTO ResourceRequirement
    (requirement_id, program_id, location_id, product_id, quantity_required,
     quantity_committed, quantity_fulfilled, priority, fulfillment_status, needed_by_date) VALUES
    (1, 1, 4, 1, 200, 0, 0, 'Critical', 'Unfulfilled', DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY)),
    (2, 1, 4, 2,  80, 0, 0, 'High',     'Unfulfilled', DATE_ADD(CURRENT_DATE, INTERVAL 21 DAY)),
    (3, 1, 4, 3, 100, 0, 0, 'Critical', 'Unfulfilled', DATE_ADD(CURRENT_DATE, INTERVAL 25 DAY)),
    (4, 1, 5, 4, 150, 0, 0, 'High',     'Unfulfilled', DATE_ADD(CURRENT_DATE, INTERVAL 28 DAY)),
    (5, 2, 6, 1,  60, 0, 0, 'High',     'Unfulfilled', DATE_ADD(CURRENT_DATE, INTERVAL 20 DAY)),
    (6, 2, 6, 6,  40, 0, 0, 'Medium',   'Unfulfilled', DATE_ADD(CURRENT_DATE, INTERVAL 35 DAY));
