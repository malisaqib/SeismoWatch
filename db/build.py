"""Rebuild the SeismoWatch database from the numbered SQL files in this folder.

    python db/build.py            tables, rules and sample data
    python db/build.py --empty    tables and rules only

This deletes the existing database first. It only touches the project's own
Docker container, never a MySQL server installed on your machine.

A file can start with a line such as "-- needs: Beneficiary, FieldTeam". If one
of those tables does not exist yet, the file is skipped and reported.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values

DB_FOLDER = Path(__file__).resolve().parent
PROJECT = DB_FOLDER.parent
SAMPLE_DATA_PREFIX = "6"


class BuildError(Exception):
    pass


def load_settings():
    env_file = PROJECT / ".env"
    if not env_file.exists():
        raise BuildError("No .env file. Copy .env.example to .env first.")
    return {**dotenv_values(env_file), **os.environ}


def run_compose(*args, stdin=None):
    try:
        return subprocess.run(
            ["docker", "compose", *args],
            cwd=PROJECT,
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except FileNotFoundError:
        raise BuildError("Docker was not found. Install Docker Desktop and start it.")


def start_mysql():
    result = run_compose("up", "-d", "--wait")
    if result.returncode != 0:
        raise BuildError(f"MySQL did not start. Is Docker Desktop running?\n{result.stderr}")


def run_sql(sql, database="", label="SQL"):
    client = (
        'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot '
        '--default-character-set=utf8mb4 --batch --skip-column-names "$@"'
    )
    database_args = [database] if database else []
    result = run_compose("exec", "-T", "db", "sh", "-c", client, "mysql", *database_args, stdin=sql)
    if result.returncode != 0:
        raise BuildError(f"{label} failed:\n{result.stderr.strip()}")
    return result.stdout


def fill_placeholders(sql, settings, label):
    def value_of(match):
        name = match.group(1)
        if not settings.get(name):
            raise BuildError(f"{label} needs {name}, which is missing from .env.")
        return settings[name]

    return re.sub(r"\$\{([A-Z_]+)\}", value_of, sql)


def needed_tables(sql):
    match = re.search(r"^-- needs:(.*)$", sql, re.MULTILINE)
    return {name.strip() for name in match.group(1).split(",")} if match else set()


def existing_tables(database):
    return set(run_sql("SHOW TABLES", database).split())


def build(settings, with_sample_data=True, report=print):
    database = settings["MYSQL_DATABASE"]
    if not re.fullmatch(r"\w+", database):
        raise BuildError("MYSQL_DATABASE may only contain letters, numbers and underscores.")

    start_mysql()
    run_sql(f"DROP DATABASE IF EXISTS {database}; CREATE DATABASE {database} CHARACTER SET utf8mb4;")

    for path in sorted(DB_FOLDER.glob("[0-9][0-9]_*.sql")):
        if path.name.startswith(SAMPLE_DATA_PREFIX) and not with_sample_data:
            continue
        sql = path.read_text(encoding="utf-8-sig")
        missing = needed_tables(sql) - existing_tables(database)
        if missing:
            report(f"skipped  {path.name}  (waiting for {', '.join(sorted(missing))})")
            continue
        run_sql(fill_placeholders(sql, settings, path.name), database, path.name)
        report(f"ok       {path.name}")


def main():
    parser = argparse.ArgumentParser(description="Rebuild the SeismoWatch database.")
    parser.add_argument("--empty", action="store_true", help="leave out the sample data")
    args = parser.parse_args()
    try:
        settings = load_settings()
        build(settings, with_sample_data=not args.empty)
    except BuildError as error:
        sys.exit(f"\n{error}")
    print(f"\nDatabase '{settings['MYSQL_DATABASE']}' is ready on port {settings['MYSQL_PORT']}.")


if __name__ == "__main__":
    main()
