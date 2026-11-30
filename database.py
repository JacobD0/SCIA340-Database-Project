
"""Reusable Neon PostgreSQL database connection."""

import os
import uuid
from contextlib import contextmanager

import psycopg2
from dotenv import load_dotenv


load_dotenv()


@contextmanager
def database_connection(user_id=None):
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is missing from the environment."
        )

    # Validate the user ID when one is provided
    if user_id is not None:
        try:
            user_id = str(uuid.UUID(str(user_id)))
        except (ValueError, TypeError, AttributeError):
            raise RuntimeError("Invalid user ID.")

    conn = psycopg2.connect(
        database_url,
        sslmode="require",
        connect_timeout=10
    )

    try:
        with conn:
            # Set the authenticated user's context for this transaction
            if user_id is not None:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT set_config(
                            'app.user_id',
                            %s,
                            true
                        );
                        """,
                        (user_id,)
                    )

            yield conn

    finally:
        conn.close()


def test_connection():
    with database_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            return cur.fetchone()[0] == 1
