"""MySQL connections for the app."""

import os
from contextlib import contextmanager
from functools import lru_cache

from dotenv import load_dotenv
from mysql.connector.pooling import MySQLConnectionPool

load_dotenv()


@lru_cache(maxsize=1)
def get_pool():
    return MySQLConnectionPool(
        pool_name="seismowatch",
        pool_size=5,
        host=os.environ["MYSQL_HOST"],
        port=int(os.environ["MYSQL_PORT"]),
        database=os.environ["MYSQL_DATABASE"],
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
    )


@contextmanager
def get_cursor(user_id=None):
    """Run queries in one transaction. Rows come back as dictionaries.

    Pass the signed-in user's ID for anything that writes. The audit trigger
    records it.

        with get_cursor(user_id) as cursor:
            cursor.execute("SELECT * FROM Disaster WHERE disaster_id = %s", (1,))
            disaster = cursor.fetchone()
    """
    connection = get_pool().get_connection()
    try:
        cursor = connection.cursor(dictionary=True, buffered=True)
        # Set every time, because pooled connections are shared between users.
        cursor.execute("SET @app_user_id = %s", (user_id,))
        yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def insert_row(cursor, table, values):
    """Add one row and return its new ID. Column names must come from our own code."""
    columns = ", ".join(values)
    placeholders = ", ".join(["%s"] * len(values))
    cursor.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", tuple(values.values())
    )
    return cursor.lastrowid


def update_row(cursor, table, key, changes):
    """Change one row. Column names must come from our own code."""
    if not changes:
        return
    assignments = ", ".join(f"{column} = %s" for column in changes)
    conditions = " AND ".join(f"{column} = %s" for column in key)
    cursor.execute(
        f"UPDATE {table} SET {assignments} WHERE {conditions}",
        (*changes.values(), *key.values()),
    )
