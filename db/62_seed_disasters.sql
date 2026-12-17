-- Sample data for testing and demos. Figures are illustrative, not official.
-- The IDs are fixed so that the other sample files can refer to them.

INSERT INTO DisasterType (disaster_type_id, type_name, description) VALUES
    (1, 'Flood', 'River and flash flooding, mostly from monsoon rain'),
    (2, 'Earthquake', 'Ground shaking that damages buildings and roads'),
    (3, 'Drought', 'Long water shortage affecting crops, livestock and drinking water'),
    (4, 'Cyclone', 'Tropical storm affecting the coast of Sindh and Balochistan'),
    (5, 'Landslide', 'Falling rock or soil, often after heavy rain'),
    (6, 'GLOF', 'Glacial lake outburst flood in the northern valleys'),
    (7, 'Heatwave', 'Several days of dangerous heat');

INSERT INTO Disaster
    (disaster_id, disaster_type_id, disaster_name, severity_level, declaration_date,
     projected_end_date, actual_end_date, status, description) VALUES
    (1, 1, '2022 Monsoon Floods', 'Critical', '2022-08-15', '2022-12-31', '2023-01-31', 'Closed',
     'Widespread flooding across Sindh, southern Punjab and Balochistan'),
    (2, 2, 'Balochistan Earthquake Response', 'High', '2026-09-10', '2027-03-31', NULL, 'Active',
     'Earthquake damage to homes and roads around Usta Muhammad'),
    (3, 6, 'Hunza Glacial Lake Flood', 'Medium', '2026-07-02', '2026-12-31', NULL, 'Recovery',
     'Flood from a glacial lake that cut off villages in the upper valley');

INSERT INTO DisasterLocation
    (location_id, disaster_id, province, district, tehsil, affected_population,
     latitude, longitude, location_status) VALUES
    (1, 1, 'Sindh', 'Larkana', 'Larkana', 450000, 27.560000, 68.210000, 'Cleared'),
    (2, 1, 'Sindh', 'Jacobabad', 'Jacobabad', 380000, 28.280000, 68.440000, 'Cleared'),
    (3, 1, 'Punjab', 'Rajanpur', 'Rajanpur', 220000, 29.100000, 70.330000, 'Cleared'),
    (4, 2, 'Balochistan', 'Usta Muhammad', 'Usta Muhammad', 150000, 28.180000, 68.040000, 'Active'),
    (5, 2, 'Balochistan', 'Jaffarabad', 'Dera Allah Yar', 90000, 28.370000, 68.350000, 'Active'),
    (6, 3, 'GB', 'Hunza', 'Gojal', 12000, 36.460000, 74.880000, 'Active');

INSERT INTO ReliefCamp (location_id, camp_no, camp_name, capacity, camp_status) VALUES
    (1, 1, 'Larkana Central Camp', 5000, 'Closed'),
    (4, 1, 'Usta Muhammad School Camp', 3000, 'Open'),
    (4, 2, 'Usta Muhammad Stadium Camp', 1200, 'Full'),
    (5, 1, 'Dera Allah Yar Camp', 1500, 'Open'),
    (6, 1, 'Gojal Community Hall', 200, 'Open');
