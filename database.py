
"""Reusable Neon PostgreSQL database connection."""

import os
from contextlib import contextmanager

import psycopg2
from dotenv import load_dotenv


load_dotenv()


@contextmanager
def database_connection():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is missing from the environment."
        )

    conn = psycopg2.connect(
        database_url,
        sslmode="require",
        connect_timeout=10
    )

    try:
        with conn:
            yield conn
    finally:
        conn.close()


def test_connection():
    with database_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            return cur.fetchone()[0] == 1
