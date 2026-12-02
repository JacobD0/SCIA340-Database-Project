"""Persistent security audit reporting for internal users."""

import psycopg2

from database import database_connection


def record_event(store, actor, action, target):
    """
    Compatibility helper.

    Important events are recorded by protected SQL
    functions inside the same transaction as the
    operation, not by client-supplied identities.
    """
    return False


def audit_menu(account, store):
    valid = (
        account.get("role") in ("admin", "auditor")
        and account.get("session_token")
    )

    if not valid:
        print(
            "Access denied. An authenticated "
            "internal session is required."
        )
        return

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT *
                    FROM public.internal_audit_report(%s)
                    """,
                    (account["session_token"],)
                )

                events = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print(
            "Audit access denied or "
            "internal session expired."
        )
        return

    print("\n===== SECURITY AUDIT EVENTS =====")

    if not events:
        print("No audit events recorded yet.")
        return

    for event in events:
        (
            event_id,
            actor_id,
            event_type,
            target_table,
            target_id,
            details,
            created_at
        ) = event

        print("-------------------------")
        print(f"Event #{event_id} | {created_at}")
        print(f"Actor: {actor_id}")
        print(f"Action: {event_type}")
        print(f"Target: {target_table} / {target_id}")

        if details:
            print(f"Details: {details}")