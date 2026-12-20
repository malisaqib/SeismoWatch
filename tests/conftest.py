"""Tests run against their own database, so they never touch your main one."""

import sys
from pathlib import Path

import mysql.connector
import pytest
from fastapi.testclient import TestClient

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from app import database  # noqa: E402
from app.main import app  # noqa: E402
from db.build import build, load_settings  # noqa: E402


@pytest.fixture(scope="session")
def settings():
    test_settings = {
        **load_settings(),
        "MYSQL_DATABASE": "seismowatch_test",
        "MYSQL_USER": "seismo_app_test",
        "SEARCH_MYSQL_USER": "seismo_search_test",
    }
    build(test_settings, report=lambda line: None)
    # Code that reads its settings from the environment, such as the search
    # pipeline, must also use the test database and accounts.
    with pytest.MonkeyPatch.context() as environment:
        for name in ("MYSQL_DATABASE", "MYSQL_USER", "SEARCH_MYSQL_USER"):
            environment.setenv(name, test_settings[name])
        yield test_settings


def connect(settings, user, password):
    return mysql.connector.connect(
        host=settings["MYSQL_HOST"],
        port=int(settings["MYSQL_PORT"]),
        database=settings["MYSQL_DATABASE"],
        user=user,
        password=password,
    )


def cursor_for(connection):
    """Give a cursor and undo everything the test did afterwards."""
    cursor = connection.cursor(dictionary=True, buffered=True)
    yield cursor
    connection.rollback()
    connection.close()


@pytest.fixture
def root(settings):
    """Full access, for testing constraints and triggers."""
    yield from cursor_for(connect(settings, "root", settings["MYSQL_ROOT_PASSWORD"]))


@pytest.fixture
def app_user(settings):
    """The limited account the app uses."""
    yield from cursor_for(connect(settings, settings["MYSQL_USER"], settings["MYSQL_PASSWORD"]))


@pytest.fixture
def client(settings, monkeypatch):
    """The API. Unlike the cursors above, what it saves stays until the next test run."""
    for name, value in settings.items():
        if name.startswith("MYSQL_"):
            monkeypatch.setenv(name, value)
    database.get_pool.cache_clear()
    yield TestClient(app)
    database.get_pool.cache_clear()


@pytest.fixture
def needs_tables(root):
    """Skip a test until the tables it reads have been merged."""

    def check(*tables):
        root.execute("SHOW TABLES")
        existing = {next(iter(row.values())) for row in root.fetchall()}
        missing = set(tables) - existing
        if missing:
            pytest.skip(f"waiting for {', '.join(sorted(missing))}")

    return check
