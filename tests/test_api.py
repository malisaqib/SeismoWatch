import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app


@pytest.fixture
def client(settings, monkeypatch):
    for name, value in settings.items():
        if name.startswith("MYSQL_"):
            monkeypatch.setenv(name, value)
    database.get_pool.cache_clear()
    yield TestClient(app)
    database.get_pool.cache_clear()


def test_health_reaches_the_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "seismowatch_test"


def test_user_does_not_carry_over_to_the_next_request(client):
    for user_id in (7, None):
        with database.get_cursor(user_id) as cursor:
            cursor.execute("SELECT @app_user_id AS user_id")
            assert cursor.fetchone()["user_id"] == user_id


def test_failed_work_is_rolled_back(client):
    with pytest.raises(ValueError):
        with database.get_cursor() as cursor:
            cursor.execute("INSERT INTO DisasterType (type_name) VALUES ('Temporary')")
            raise ValueError
    with database.get_cursor() as cursor:
        cursor.execute("SELECT * FROM DisasterType WHERE type_name = 'Temporary'")
        assert cursor.fetchone() is None


def test_database_errors_become_clear_responses(client):
    def add_duplicate():
        with database.get_cursor() as cursor:
            cursor.execute("INSERT INTO DisasterType (type_name) VALUES ('Flood')")

    app.add_api_route("/test-duplicate", add_duplicate)
    response = client.get("/test-duplicate")
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]
