-- Sample data for testing and demos. Figures are illustrative, not official.
-- The IDs are fixed so that the other sample files can refer to them.

INSERT INTO DisasterType (disaster_type_id, type_name, description) VALUES
    (1, 'Flood', 'Water covering land after heavy rain or a river overflowing'),
    (2, 'Earthquake', 'Ground shaking that damages buildings and roads'),
    (3, 'Drought', 'Months of low rain that dry up crops, wells and grazing land'),
    (4, 'Cyclone', 'Tropical storm affecting the coast of Sindh and Balochistan'),
    (5, 'Landslide', 'Falling rock or soil, often after heavy rain'),
    (6, 'GLOF', 'Glacial lake outburst flood in the northern valleys'),
    (7, 'Heatwave', 'Several days of dangerous heat');

INSERT INTO Disaster
    (disaster_id, disaster_type_id, disaster_name, severity_level, declaration_date,
     projected_end_date, actual_end_date, status, description) VALUES
    (1, 1, 'Indus Valley Floods', 'Critical', '2025-08-20', '2025-12-15', '2026-01-10', 'Closed',
     'River flooding in upper Sindh and southern Punjab after record monsoon rain'),
    (2, 2, 'Harnai Earthquake', 'High', '2026-09-10', '2027-03-31', NULL, 'Active',
     'Collapsed mud houses and blocked mountain roads in Harnai and Ziarat'),
    (3, 6, 'Hunza Glacial Lake Flood', 'Medium', '2026-07-02', '2026-12-31', NULL, 'Recovery',
     'Flood from a glacial lake that cut off villages in the upper valley');

INSERT INTO DisasterLocation
    (location_id, disaster_id, province, district, tehsil, affected_population,
     latitude, longitude, location_status) VALUES
    (1, 1, 'Sindh', 'Dadu', 'Johi', 310000, 26.690000, 67.610000, 'Cleared'),
    (2, 1, 'Sindh', 'Jacobabad', 'Thul', 265000, 28.240000, 68.780000, 'Cleared'),
    (3, 1, 'Punjab', 'Rajanpur', 'Jampur', 140000, 29.640000, 70.600000, 'Cleared'),
    (4, 2, 'Balochistan', 'Harnai', 'Harnai', 85000, 30.100000, 67.940000, 'Active'),
    (5, 2, 'Balochistan', 'Ziarat', 'Ziarat', 40000, 30.380000, 67.720000, 'Active'),
    (6, 3, 'GB', 'Hunza', 'Gojal', 12000, 36.460000, 74.880000, 'Active');

INSERT INTO ReliefCamp (location_id, camp_no, camp_name, capacity, camp_status) VALUES
    (1, 1, 'Johi Government High School', 2500, 'Closed'),
    (4, 1, 'Harnai Degree College', 1800, 'Open'),
    (4, 2, 'Harnai Cricket Ground', 900, 'Full'),
    (5, 1, 'Ziarat Rest House', 600, 'Open'),
    (6, 1, 'Gojal Community Hall', 200, 'Open');
