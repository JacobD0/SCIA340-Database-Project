
"""Persistent security audit reporting for internal users."""

import psycopg2
from datetime import datetime, timedelta

from database import database_connection


def record_event(store, actor, action, target):
    """
    Compatibility helper.

    Important events are recorded by protected SQL
    functions inside the same transaction as the operation.
    """
    return False


def fetch_audit_events(session_token):
    """Retrieve audit events through the protected SQL function."""

    with database_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT *
                FROM public.internal_audit_report(%s)
                """,
                (session_token,)
            )

            return cur.fetchall()


def display_events(events):
    """Display a collection of audit events."""

    print("\n========== SECURITY AUDIT EVENTS ==========")

    if not events:
        print("No audit events found for this time period.")
        return

    events = sorted(events, key=lambda event: event[6], reverse=True)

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

        print("\n--------------------------------------------")
        print(f"Event ID: {event_id}")
        print(f"Date/Time: {created_at}")
        print(f"Actor: {actor_id}")
        print(f"Action: {event_type}")
        print(f"Target: {target_table} / {target_id}")

        if details:
            print(f"Details: {details}")

    print("\n============================================")
    print(f"Total events: {len(events)}")


def filter_events_by_date(events, start_date, end_date):
    """Filter events using their creation dates."""

    filtered = []

    for event in events:
        created_at = event[6]

        if created_at.date() >= start_date and created_at.date() <= end_date:
            filtered.append(event)

    return filtered


def audit_menu(account, store):
    """Interactive audit reporting menu."""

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

    while True:
        print("\n========== AUDIT REPORTING ==========")
        print("1. Today's logs")
        print("2. Yesterday's logs")
        print("3. Last 7 days")
        print("4. Last 30 days")
        print("5. Search a specific date")
        print("6. View all logs")
        print("7. Log out")

        choice = input("\nSelect an option: ").strip()

        if choice == "7":
            print("Returning to the previous menu.")
            return

        today = datetime.now().astimezone().date()

        if choice == "1":
            start_date = today
            end_date = today
            title = "TODAY'S LOGS"

        elif choice == "2":
            start_date = today - timedelta(days=1)
            end_date = start_date
            title = "YESTERDAY'S LOGS"

        elif choice == "3":
            start_date = today - timedelta(days=6)
            end_date = today
            title = "LAST 7 DAYS"

        elif choice == "4":
            start_date = today - timedelta(days=29)
            end_date = today
            title = "LAST 30 DAYS"

        elif choice == "5":
            date_input = input(
                "Enter date (YYYY-MM-DD): "
            ).strip()

            try:
                start_date = datetime.strptime(
                    date_input, "%Y-%m-%d"
                ).date()
                end_date = start_date
                title = f"LOGS FOR {date_input}"

            except ValueError:
                print("Invalid date. Please use YYYY-MM-DD.")
                continue

        elif choice == "6":
            title = "ALL AUDIT LOGS"
            start_date = None
            end_date = None

        else:
            print("Invalid option. Please try again.")
            continue

        try:
            events = fetch_audit_events(
                account["session_token"]
            )

            if start_date is not None:
                events = filter_events_by_date(
                    events, start_date, end_date
                )

            print(f"\nShowing: {title}")
            display_events(events)

            input("\nPress Enter to return to the audit menu.")

        except (psycopg2.Error, RuntimeError):
            print(
                "\nAudit access denied or "
                "internal session expired."
            )
            return
