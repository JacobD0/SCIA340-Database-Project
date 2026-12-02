"""Persistent support staff workflow using Neon sessions."""

import psycopg2

from database import database_connection


def _token(account):
    valid = (
        account.get("role") == "support"
        and account.get("active", True)
        and account.get("session_token")
    )

    if not valid:
        print(
            "Access denied. Sign in using "
            "your Neon support account."
        )
        return None

    return account["session_token"]


def support_staff_menu(account, store):
    if not _token(account):
        return

    while True:
        print("\n===== SUPPORT EMPLOYEE MENU =====")
        print("1. View My Assigned Cases")
        print("2. Log Out")

        choice = input("Select an option: ").strip()

        if choice == "1":
            view_assigned_cases(account, store)

        elif choice == "2":
            return

        else:
            print("Invalid selection.")


def view_assigned_cases(account, store):
    token = _token(account)

    if not token:
        return

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT *
                    FROM public.internal_staff_cases(%s)
                    """,
                    (token,)
                )

                cases = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print(
            "Could not load assigned cases; "
            "session may have expired."
        )
        return

    print("\n===== MY ASSIGNED CASES =====")

    if not cases:
        print("No cases assigned to you.")
        return

    for index, case in enumerate(cases, 1):
        case_id, order_id, _, _, status, _, _ = case

        print(
            f"{index}. Case {case_id} "
            f"| Order {order_id} "
            f"| {status.title()}"
        )

    value = input(
        "Case number to investigate (0 to return): "
    ).strip()

    if value == "0":
        return

    if not (
        value.isdecimal()
        and 1 <= int(value) <= len(cases)
    ):
        print("Invalid case number.")
        return

    (
        case_id,
        order_id,
        reporter_id,
        description,
        status,
        resolution,
        created_at
    ) = cases[int(value) - 1]

    print("\n===== ASSIGNED CASE DETAILS =====")
    print(f"Case ID: {case_id}")
    print(f"Order ID: {order_id}")
    print(f"Reporter ID: {reporter_id}")
    print(f"Created: {created_at}")
    print(f"Description: {description}")
    print(f"Status: {status.title()}")

    if resolution:
        print(f"Resolution: {resolution}")

    if status == "open":
        confirm = input(
            "Mark as Investigating? (y/n): "
        ).strip().lower()

        if confirm != "y":
            return

        next_status = "investigating"
        next_resolution = None

    elif status == "investigating":
        confirm = input(
            "Resolve this case? (y/n): "
        ).strip().lower()

        if confirm != "y":
            return

        while True:
            next_resolution = input(
                "Resolution (1-500 characters): "
            ).strip()

            valid = (
                1 <= len(next_resolution) <= 500
                and all(
                    ord(c) >= 32 and ord(c) != 127
                    for c in next_resolution
                )
            )

            if valid:
                break

            print("Enter 1-500 printable characters.")

        next_status = "resolved"

    else:
        print("This case cannot be advanced.")
        return

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT public.internal_staff_update_case(
                        %s,
                        %s::uuid,
                        %s,
                        %s
                    )
                    """,
                    (
                        token,
                        str(case_id),
                        next_status,
                        next_resolution
                    )
                )

                success = cur.fetchone()[0]

    except (psycopg2.Error, RuntimeError):
        print(
            "Case update denied. "
            "Check assignment, status, and session."
        )
        return

    if success:
        print(
            "Case saved in Neon with status: "
            f"{next_status.title()}."
        )