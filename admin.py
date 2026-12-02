"""Persistent administrator operations backed by Neon."""

from getpass import getpass

import psycopg2

from database import database_connection
from audit import audit_menu


def setup_demo_admin(store):
    # Permanent administrator accounts are stored in Neon.
    return


def _token(account):
    valid = (
        account.get("role") == "admin"
        and account.get("active", True)
        and account.get("session_token")
    )

    if not valid:
        print(
            "Access denied. Sign in using "
            "a permanent Neon administrator account."
        )
        return None

    return account["session_token"]


def create_staff_account(account, store, role):
    token = _token(account)

    if not token or role not in ("support", "auditor"):
        return

    name = input(
        "Employee display name (0 to cancel): "
    ).strip()

    if name == "0" or not 1 <= len(name) <= 80:
        return

    email = input(
        "Synthetic employee email: "
    ).strip().lower()

    if "@" not in email:
        print("Invalid email.")
        return

    while True:
        password = getpass(
            f"Password for {role} account (12-72 bytes): "
        )

        if not (
            12 <= len(password.encode("utf-8")) <= 72
        ):
            print("Password must be 12-72 bytes.")
            continue

        confirmation = getpass("Confirm password: ")

        if password == confirmation:
            break

        print("Passwords do not match.")

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT public.internal_admin_create_account(
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    """,
                    (
                        token,
                        email,
                        name,
                        role,
                        password
                    )
                )

                created = cur.fetchone()[0]

    except (psycopg2.Error, RuntimeError):
        print(
            "Account creation denied. "
            "Check duplicate email, session, and SQL setup."
        )
        return

    finally:
        del password

    print(
        f"{role.capitalize()} account created in Neon."
    )
    print(f"Internal user ID: {created}")


def assign_case(account, store):
    token = _token(account)

    if not token:
        return

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT *
                    FROM public.internal_admin_list_cases(%s)
                    """,
                    (token,)
                )

                cases = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print(
            "Unable to list cases; session may be expired."
        )
        return

    print("\n===== ASSIGN / REASSIGN SUPPORT CASE =====")

    if not cases:
        print("No assignable cases.")
        return

    for number, case in enumerate(cases, 1):
        case_id, status, staff_id, created_at = case

        assigned = (
            "Assigned"
            if staff_id
            else "Unassigned"
        )

        print(
            f"{number}. Case {case_id} "
            f"| {status.title()} "
            f"| {assigned}"
        )

    choice = input(
        "Case number (0 to cancel): "
    ).strip()

    if choice == "0":
        return

    if not (
        choice.isdecimal()
        and 1 <= int(choice) <= len(cases)
    ):
        print("Invalid case number.")
        return

    case_id = cases[int(choice) - 1][0]

    staff_email = input(
        "Active support employee email: "
    ).strip().lower()

    confirm = input(
        f"Assign case to {staff_email}? (y/n): "
    ).strip().lower()

    if confirm != "y":
        return

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT public.internal_admin_assign_case(
                        %s,
                        %s::uuid,
                        %s
                    )
                    """,
                    (
                        token,
                        str(case_id),
                        staff_email
                    )
                )

                success = cur.fetchone()[0]

    except (psycopg2.Error, RuntimeError):
        print(
            "Assignment denied. "
            "Check case, employee, and session."
        )
        return

    if success:
        print("Case assignment saved in Neon.")


def change_account_status(account, store):
    token = _token(account)

    if not token:
        return

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT *
                    FROM public.internal_admin_list_users(%s)
                    """,
                    (token,)
                )

                users = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print(
            "Unable to list accounts; "
            "session may be expired."
        )
        return

    print("\n===== ACCOUNT STATUS =====")

    for number, user in enumerate(users, 1):
        user_id, email, role, status = user

        print(
            f"{number}. {email} | {role} | {status}"
        )

    choice = input(
        "Account number (0 to cancel): "
    ).strip()

    if choice == "0":
        return

    if not (
        choice.isdecimal()
        and 1 <= int(choice) <= len(users)
    ):
        print("Invalid account number.")
        return

    user_id, email, role, status = users[int(choice) - 1]

    if status == "closed":
        print(
            "Closed accounts cannot be reopened through this menu."
        )
        return

    new_status = (
        "suspended"
        if status == "active"
        else "active"
    )

    confirm = input(
        f"Set {email} to {new_status}? (y/n): "
    ).strip().lower()

    if confirm != "y":
        return

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT public.internal_admin_set_status(
                        %s,
                        %s::uuid,
                        %s
                    )
                    """,
                    (
                        token,
                        str(user_id),
                        new_status
                    )
                )

                success = cur.fetchone()[0]

    except (psycopg2.Error, RuntimeError):
        print("Status change denied by Neon.")
        return

    if success:
        print(f"{email} is now {new_status}.")


def admin_menu(account, store):
    if not _token(account):
        return

    while True:
        print("\n===== ADMINISTRATOR MENU =====")
        print("1. Create Support Employee")
        print("2. Create Auditor")
        print("3. Assign or Reassign Support Case")
        print("4. Suspend or Reactivate Account")
        print("5. View Security Audit Events")
        print("6. Log Out")

        choice = input(
            "Select an option (1-6): "
        ).strip()

        if choice == "1":
            create_staff_account(
                account,
                store,
                "support"
            )

        elif choice == "2":
            create_staff_account(
                account,
                store,
                "auditor"
            )

        elif choice == "3":
            assign_case(account, store)

        elif choice == "4":
            change_account_status(account, store)

        elif choice == "5":
            audit_menu(account, store)

        elif choice == "6":
            return

        else:
            print("Invalid selection.")