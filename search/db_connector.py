"""Read search documents and mark indexed records using the FR-S04 account."""

import json
import os
from contextlib import contextmanager
from hashlib import sha256

from dotenv import load_dotenv


@contextmanager
def search_cursor():
    import mysql.connector

    load_dotenv()
    connection = mysql.connector.connect(
        host=os.environ["MYSQL_HOST"],
        port=int(os.environ["MYSQL_PORT"]),
        database=os.environ["MYSQL_DATABASE"],
        user=os.environ["SEARCH_MYSQL_USER"],
        password=os.environ["SEARCH_MYSQL_PASSWORD"],
    )
    cursor = connection.cursor(dictionary=True, buffered=True)
    try:
        yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


REPORTS_SQL = """
    SELECT r.*, t.program_id, l.disaster_id, l.district, l.tehsil,
           d.disaster_name
    FROM IncidentReport r
    JOIN FieldTeam t ON t.team_id = r.team_id
    JOIN DisasterLocation l ON l.location_id = r.location_id
    JOIN Disaster d ON d.disaster_id = l.disaster_id
"""
PROGRAMS_SQL = """
    SELECT p.*, d.disaster_name, d.severity_level
    FROM ReliefProgram p
    JOIN Disaster d ON d.disaster_id = p.disaster_id
"""


def document(kind, record_id, text, metadata, embedded_at=None, original=None):
    """A stable document ID and fingerprint for reconciliation after a rebuild."""
    key = f"{kind}_{record_id}"
    metadata = {**metadata, "kind": kind, "record_id": record_id}
    fingerprint = sha256(json.dumps([text, metadata], sort_keys=True).encode()).hexdigest()
    return {
        "id": key, "text": text, "metadata": {**metadata, "fingerprint": fingerprint},
        "embedded_at": embedded_at, "original": original or {},
    }


def date_number(value):
    return int(value.strftime("%Y%m%d")) if value else 0


def read_documents():
    """Include already-indexed rows so stale/deleted vectors never become sources."""
    with search_cursor() as cursor:
        cursor.execute("SHOW TABLES")
        tables = {next(iter(row.values())) for row in cursor.fetchall()}
        documents = []
        if {"IncidentReport", "FieldTeam", "DisasterLocation", "Disaster"} <= tables:
            cursor.execute(REPORTS_SQL)
            for row in cursor.fetchall():
                documents.append(document(
                    "report", row["report_id"],
                    f"{row['report_title']}\n{row['report_body']}\n"
                    f"Location: {row['tehsil']}, {row['district']}. "
                    f"Disaster: {row['disaster_name']}. Severity: {row['severity_flag']}. "
                    f"Team status: {row['team_status_reported']}. Date: {row['report_date']}",
                    {
                        "disaster_id": row["disaster_id"], "program_id": row["program_id"],
                        "location_id": row["location_id"], "district": row["district"],
                        "districts": json.dumps([row["district"]]),
                        "date": date_number(row["report_date"]), "severity": row["severity_flag"],
                    }, row["embedded_at"], row,
                ))
        if {"ReliefProgram", "Disaster"} <= tables:
            districts = {}
            if {"FieldTeam", "DisasterLocation"} <= tables:
                cursor.execute("""SELECT DISTINCT t.program_id, l.district FROM FieldTeam t
                                  JOIN DisasterLocation l ON l.location_id = t.location_id""")
                for row in cursor.fetchall():
                    districts.setdefault(row["program_id"], set()).add(row["district"])
            if {"ResourceRequirement", "DisasterLocation"} <= tables:
                cursor.execute("""SELECT DISTINCT r.program_id, l.district FROM ResourceRequirement r
                                  JOIN DisasterLocation l ON l.location_id = r.location_id""")
                for row in cursor.fetchall():
                    districts.setdefault(row["program_id"], set()).add(row["district"])
            cursor.execute(PROGRAMS_SQL)
            for row in cursor.fetchall():
                places = sorted(districts.get(row["program_id"], set()))
                documents.append(document(
                    "program", row["program_id"],
                    f"{row['program_name']}\n{row['objectives'] or ''}\n{row['summary'] or ''}\n"
                    f"Disaster: {row['disaster_name']}. Districts: {', '.join(places)}. "
                    f"Start: {row['start_date']}. Severity: {row['severity_level']}.",
                    {
                        "disaster_id": row["disaster_id"], "program_id": row["program_id"],
                        "location_id": 0, "district": ", ".join(places),
                        "districts": json.dumps(places), "date": date_number(row["start_date"]),
                        "severity": row["severity_level"],
                    }, row["embedded_at"], row,
                ))
        return documents


def mark_embedded(doc):
    """Update only embedded_at; do not mark text changed during the embedding."""
    metadata = doc["metadata"]
    original = doc["original"]
    if metadata["kind"] == "report":
        table, key, fields = "IncidentReport", "report_id", (
            "report_title", "report_body", "team_id", "location_id", "report_date",
            "severity_flag", "team_status_reported",
        )
    else:
        table, key, fields = "ReliefProgram", "program_id", (
            "program_name", "objectives", "summary", "disaster_id", "start_date",
        )
    # Identifiers are selected only from fixed constants above.
    conditions = " AND ".join(f"BINARY {field} <=> BINARY %s" for field in fields)
    with search_cursor() as cursor:
        cursor.execute(
            f"UPDATE {table} SET embedded_at = CURRENT_TIMESTAMP "
            f"WHERE {key} = %s AND {conditions}",
            (metadata["record_id"], *(original[field] for field in fields)),
        )
