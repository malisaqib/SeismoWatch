import json

import pytest
from mysql.connector import Error, errorcode

ADD_LOCATION = """
    INSERT INTO DisasterLocation
        (disaster_id, province, district, tehsil, affected_population, latitude, longitude)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
"""
ADD_DISASTER = """
    INSERT INTO Disaster
        (disaster_type_id, disaster_name, severity_level, declaration_date, projected_end_date)
    VALUES (1, 'Test flood', 'Low', %s, %s)
"""


def assert_rejected(cursor, expected_error, sql, values=()):
    with pytest.raises(Error) as caught:
        cursor.execute(sql, values)
    assert caught.value.errno == expected_error


def audit_rows(cursor, disaster_id):
    cursor.execute(
        "SELECT * FROM AuditLog WHERE table_name = 'Disaster' AND record_id = %s", (disaster_id,)
    )
    return cursor.fetchall()


def test_same_tehsil_twice_is_rejected(root):
    values = (2, "Balochistan", "Usta Muhammad", "usta muhammad", 10, 28.2, 68.0)
    assert_rejected(root, errorcode.ER_DUP_ENTRY, ADD_LOCATION, values)


def test_same_tehsil_in_another_disaster_is_accepted(root):
    root.execute(ADD_LOCATION, (3, "Balochistan", "Usta Muhammad", "Usta Muhammad", 10, 28.2, 68.0))


@pytest.mark.parametrize(
    "population, latitude, longitude",
    [(-1, 30, 70), (10, 22.9, 70), (10, 38.1, 70), (10, 30, 59.9), (10, 30, 78.1)],
)
def test_location_values_outside_range_are_rejected(root, population, latitude, longitude):
    values = (2, "Sindh", "Sukkur", "Rohri", population, latitude, longitude)
    assert_rejected(root, errorcode.ER_CHECK_CONSTRAINT_VIOLATED, ADD_LOCATION, values)


def test_disaster_cannot_end_before_it_starts(root):
    assert_rejected(
        root, errorcode.ER_CHECK_CONSTRAINT_VIOLATED, ADD_DISASTER, ("2026-10-10", "2026-10-09")
    )


def test_disaster_can_end_on_its_first_day(root):
    root.execute(ADD_DISASTER, ("2026-10-10", "2026-10-10"))


def test_camp_number_repeats_only_across_locations(root):
    add_camp = "INSERT INTO ReliefCamp (location_id, camp_no, camp_name, capacity) VALUES (%s, %s, 'Test', 10)"
    root.execute(add_camp, (6, 2))
    assert_rejected(root, errorcode.ER_DUP_ENTRY, add_camp, (6, 2))


def test_disaster_with_locations_cannot_be_deleted(root):
    assert_rejected(
        root, errorcode.ER_ROW_IS_REFERENCED_2, "DELETE FROM Disaster WHERE disaster_id = 3"
    )


def test_camps_are_deleted_with_their_location(root):
    root.execute(ADD_LOCATION, (3, "GB", "Nagar", "Nagar", 10, 36.1, 74.4))
    location_id = root.lastrowid
    root.execute(
        "INSERT INTO ReliefCamp (location_id, camp_no, camp_name, capacity) VALUES (%s, 1, 'Test', 10)",
        (location_id,),
    )
    root.execute("DELETE FROM DisasterLocation WHERE location_id = %s", (location_id,))
    root.execute("SELECT * FROM ReliefCamp WHERE location_id = %s", (location_id,))
    assert root.fetchall() == []


@pytest.mark.parametrize(
    "change, expected",
    [
        ("severity_level = 'Critical'", {"severity_level": "Critical", "status": "Active"}),
        ("status = 'Recovery'", {"severity_level": "High", "status": "Recovery"}),
        ("severity_level = 'Low', status = 'Closed'", {"severity_level": "Low", "status": "Closed"}),
    ],
)
def test_severity_or_status_change_is_logged_once(root, change, expected):
    root.execute("SET @app_user_id = 42")
    root.execute(f"UPDATE Disaster SET {change} WHERE disaster_id = 2")
    rows = audit_rows(root, 2)
    assert len(rows) == 1
    assert json.loads(rows[0]["old_value"]) == {"severity_level": "High", "status": "Active"}
    assert json.loads(rows[0]["new_value"]) == expected
    assert rows[0]["changed_by"] == 42
    assert rows[0]["changed_at"] is not None


def test_other_changes_are_not_logged(root):
    root.execute("UPDATE Disaster SET description = 'New text', severity_level = 'High' WHERE disaster_id = 2")
    assert audit_rows(root, 2) == []


def test_change_without_a_user_is_still_logged(root):
    root.execute("UPDATE Disaster SET status = 'Closed' WHERE disaster_id = 2")
    assert [row["changed_by"] for row in audit_rows(root, 2)] == [None]


def test_app_account_can_add_a_disaster_and_trigger_the_log(app_user):
    app_user.execute(ADD_DISASTER, ("2026-10-10", "2026-12-10"))
    disaster_id = app_user.lastrowid
    app_user.execute("UPDATE Disaster SET status = 'Closed' WHERE disaster_id = %s", (disaster_id,))
    assert len(audit_rows(app_user, disaster_id)) == 1


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM Disaster WHERE disaster_id = 3",
        "INSERT INTO AuditLog (table_name, record_id, action_type) VALUES ('Disaster', 1, 'UPDATE')",
        "UPDATE AuditLog SET changed_by = 1",
    ],
)
def test_app_account_cannot_delete_or_edit_the_log(app_user, sql):
    assert_rejected(app_user, errorcode.ER_TABLEACCESS_DENIED_ERROR, sql)


def test_impact_totals_match_separate_counts(root, needs_tables):
    needs_tables("ReliefProgram", "ProgramEnrollment", "FieldTeam", "Beneficiary", "AidDistribution")
    root.execute("SELECT SUM(affected_population) AS total FROM DisasterLocation WHERE disaster_id = 1")
    population = root.fetchone()["total"]
    root.execute(
        """SELECT SUM(quantity_distributed) AS total FROM AidDistribution
            WHERE program_id IN (SELECT program_id FROM ReliefProgram WHERE disaster_id = 1)"""
    )
    units = root.fetchone()["total"] or 0
    root.execute("SELECT * FROM DisasterImpactSummary WHERE disaster_id = 1")
    impact = root.fetchone()
    assert impact["affected_population"] == population
    assert impact["units_distributed"] == units
    assert impact["location_count"] == 3
