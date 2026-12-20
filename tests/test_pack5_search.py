"""Pack 5: deterministic search tests plus integration tests when teams exist."""

from datetime import date
from types import SimpleNamespace
import json

import pytest

from search.db_connector import document
from sign_in import signed_in


class MemoryCollection:
    """Small deterministic stand-in for Chroma; no model download in normal tests."""

    def __init__(self):
        self.records = {}

    def get(self, include, ids=None):
        selected = [key for key in self.records if ids is None or key in ids]
        return {"ids": selected, "metadatas": [self.records[k][1] for k in selected]}

    def upsert(self, ids, documents, metadatas):
        for key, text, meta in zip(ids, documents, metadatas):
            self.records[key] = (text, meta)

    def delete(self, ids):
        for key in ids:
            del self.records[key]

    def query(self, query_texts, n_results, where, include):
        keys = [k for k, (_, m) in self.records.items()
                if m["fingerprint"] in where["fingerprint"]["$in"]]
        words = set(query_texts[0].lower().split())
        def distance(key):
            text = self.records[key][0].lower()
            return 0.1 if any(word in text for word in words) else 1.0
        keys = sorted(keys, key=distance)[:n_results]
        return {"ids": [keys], "distances": [[distance(k) for k in keys]]}


def fake_client(answer, citations):
    def create(**_kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
            content=json.dumps({"answer": answer, "citations": citations})
        ))])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def samples():
    def record(n, text, district):
        return document("report", n, text, {
            "disaster_id": 2, "program_id": 1, "location_id": n,
            "district": district, "districts": json.dumps([district]),
            "date": 20261215, "severity": "Critical",
        })
    return [record(1, "Water shortage in Harnai.", "Harnai"),
            record(2, "Food parcels supplied in Ziarat.", "Ziarat")]


def indexed(documents):
    from search.embed_pipeline import refresh_index
    collection = MemoryCollection()
    def marker(doc):
        doc["embedded_at"] = "marked"
    def reader():
        return documents
    first = refresh_index(collection, reader, marker)
    return collection, reader, marker, first


def test_refresh_is_idempotent_and_reindexes_changed_reports():
    from search.embed_pipeline import refresh_index
    docs = samples()
    collection, reader, marker, first = indexed(docs)
    assert first["indexed"] == 2
    assert refresh_index(collection, reader, marker)["indexed"] == 0
    docs[0] = document("report", 1, "Water restored", {
        k: v for k, v in docs[0]["metadata"].items()
        if k not in {"fingerprint", "kind", "record_id"}
    })
    assert refresh_index(collection, reader, marker)["indexed"] == 1
    assert len(collection.records) == 2
    docs.pop()
    assert refresh_index(collection, reader, marker)["removed"] == 1


def test_water_shortage_returns_matched_source_and_filters():
    from search.generator import generate_answer
    from search.retriever import retrieve
    collection, reader, _, _ = indexed(samples())
    passages = retrieve("water shortage", disaster_id=2, district="harnai",
                        date_from=date(2026, 12, 12), collection=collection, reader=reader)
    assert [row["id"] for row in passages] == ["report_1"]
    result = generate_answer("Where is water needed?", passages,
                             fake_client("Harnai needs clean water.", ["report_1"]))
    assert result["sources"][0]["record_id"] == 1
    assert "report_1" in result["answer"]


def test_insufficient_evidence_and_invalid_source_ids():
    from search.generator import generate_answer
    from search.retriever import retrieve
    collection, reader, _, _ = indexed(samples())
    assert retrieve("earthquake magnitude", collection=collection, reader=reader) == []
    assert generate_answer("Anything?", [])["answer"] == "Not enough data."
    passages = retrieve("water", collection=collection, reader=reader)
    assert generate_answer("Where?", passages, fake_client("Somewhere", ["report_999"]))["sources"] == []
    assert generate_answer("Where?", passages, fake_client("Not enough data.", []))["sources"] == []


@pytest.fixture
def require_incidents(root):
    root.execute("SHOW TABLES")
    tables = {next(iter(row.values())) for row in root.fetchall()}
    if "IncidentReport" not in tables:
        pytest.skip("Waiting for FieldTeam and SystemUser from other packs.")
    return root


def test_search_account_cannot_edit_report_text(require_incidents):
    from mysql.connector import Error
    from search.db_connector import search_cursor
    # MySQL checks column access even if no row matches.
    with search_cursor() as cursor:
        cursor.execute("UPDATE IncidentReport SET embedded_at = NULL WHERE report_id = -1")
        with pytest.raises(Error) as caught:
            cursor.execute("UPDATE IncidentReport SET report_body = 'Forbidden' WHERE report_id = -1")
        assert caught.value.errno in (1142, 1143)


def test_seed_reports_and_real_mysql_citations(require_incidents):
    from search.db_connector import read_documents
    from search.retriever import retrieve
    docs = read_documents()
    reports = [d for d in docs if d["metadata"]["kind"] == "report"]
    assert len(reports) >= 30, "Seed data needs teams with field officers in their organizations."
    collection, reader, _, _ = indexed(reports)
    passages = retrieve("water shortage", collection=collection, reader=reader)
    assert passages
    assert any("water" in p["text"].lower() for p in passages)
    for passage in passages:
        require_incidents.execute("SELECT report_id FROM IncidentReport WHERE report_id = %s",
                                  (passage["metadata"]["record_id"],))
        assert require_incidents.fetchone() is not None


def test_report_text_change_clears_embedding(require_incidents):
    cursor = require_incidents
    cursor.execute("SELECT report_id FROM IncidentReport ORDER BY report_id LIMIT 1")
    row = cursor.fetchone()
    assert row is not None, "No incident reports were seeded."
    key = row["report_id"]
    cursor.execute("UPDATE IncidentReport SET embedded_at = NOW() WHERE report_id = %s", (key,))
    cursor.execute("UPDATE IncidentReport SET report_body = CONCAT(report_body, ' Edited') WHERE report_id = %s", (key,))
    cursor.execute("SELECT embedded_at FROM IncidentReport WHERE report_id = %s", (key,))
    assert cursor.fetchone()["embedded_at"] is None


def test_team_summary_returns_every_active_team_once(client, require_incidents):
    cursor = require_incidents
    cursor.execute("SELECT team_id FROM FieldTeam WHERE team_status = 'Active'")
    active = {row["team_id"] for row in cursor.fetchall()}
    response = client.get("/incidents/teams")
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == len(active)
    assert {r["team_id"] for r in rows} == active
    for row in rows:
        cursor.execute("""SELECT report_id, team_status_reported FROM IncidentReport
                          WHERE team_id = %s ORDER BY report_date DESC, report_id DESC LIMIT 1""",
                       (row["team_id"],))
        latest = cursor.fetchone()
        assert row["report_id"] == (latest["report_id"] if latest else None)
        assert row["team_status_reported"] == (latest["team_status_reported"] if latest else None)


def test_submit_and_read_incident(client, require_incidents):
    cursor = require_incidents
    cursor.execute("""
        SELECT t.team_id, t.location_id, u.user_id
        FROM FieldTeam t JOIN SystemUser u ON u.org_id = t.org_id
        WHERE t.team_status = 'Active' AND u.role = 'FieldOfficer' AND u.is_active = 1
        ORDER BY t.team_id, u.user_id LIMIT 1
    """)
    pair = cursor.fetchone()
    assert pair is not None, "Need an active seeded team and officer."
    response = client.post("/incidents", headers=signed_in(str(pair["user_id"])), json={
        "team_id": pair["team_id"], "location_id": pair["location_id"],
        "report_title": "Test field report", "report_body": "Test water shortage observation.",
        "severity_flag": "Warning", "team_status_reported": "Needs Support",
    })
    assert response.status_code == 201, response.text
    report = response.json()
    assert report["report_date"] is not None
    assert report["submitted_by"] == pair["user_id"]
    assert client.get(f"/incidents/{report['report_id']}").json() == report


def test_live_search_optional(require_incidents, tmp_path, monkeypatch):
    """Opt in once seeded database, Chroma's model and a Groq key are available."""
    import os
    from dotenv import load_dotenv
    from search.db_connector import read_documents
    from search.embed_pipeline import refresh_index
    from search.generator import generate_answer
    from search.retriever import retrieve

    load_dotenv()
    if os.environ.get("SEISMOWATCH_LIVE_SEARCH") != "1":
        pytest.skip("Set SEISMOWATCH_LIVE_SEARCH=1 for the live Chroma/Groq test.")
    assert os.environ.get("GROQ_API_KEY"), "Set the Groq key in .env."
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    first = refresh_index()
    assert first["total"] >= 30
    assert refresh_index()["indexed"] == 0
    passages = retrieve("Which locations have insufficient clean drinking water?")
    assert any("water" in p["text"].lower() for p in passages)
    result = generate_answer("Which locations have insufficient clean drinking water?", passages)
    assert result["sources"]
    assert {s["id"] for s in result["sources"]} <= {d["id"] for d in read_documents()}
    irrelevant = generate_answer("What was the exact winning score of the 2018 FIFA World Cup final?",
                                 retrieve("2018 FIFA World Cup final score"))
    assert irrelevant["answer"].lower().startswith("not enough data")
