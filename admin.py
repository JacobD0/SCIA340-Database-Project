
"""Restricted demo administrator operations."""

import hashlib
import os
from getpass import getpass

from audit import record_event, audit_menu


# =========================
# CREATE INTERNAL ACCOUNT
# =========================

def create_account_record(store, role, heading):
    print(f"\n===== {heading} =====")

    while True:
        name = input("Display name (0 to cancel): ").strip()

        if name == "0":
            return None

        if name:
            break

        print("Name cannot be empty.")

    while True:
        email = input(
            "Synthetic email (0 to cancel): "
        ).strip().lower()

        if email == "0":
            return None

        parts = email.split("@")

        if (
            len(parts) != 2
            or not parts[0]
            or "." not in parts[1]
            or " " in email
        ):
            print("Enter a valid fictional email.")

        elif email in store.accounts:
            print("That email is already registered.")

        else:
            break

    while True:
        password = getpass(
            "Create test password (12+ characters): "
        )

        if len(password) < 12:
            print("Password must be at least 12 characters.")
            continue

        confirmation = getpass("Confirm test password: ")

        if password == confirmation:
            break

        print("Passwords do not match.")

    salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    store.accounts[email] = {
        "name": name,
        "email": email,
        "role": role,
        "salt": salt,
        "password_hash": password_hash,
        "active": True,
    }

    print(f"{role.capitalize()} account created: {email}")
    return email


# =========================
# INITIAL DEMO ADMIN SETUP
# =========================

def setup_demo_admin(store):
    print("\n===== OPTIONAL LOCAL DEMO ADMIN SETUP =====")
    print("For trusted course testing only.")
    print("Accounts reset when the program exits.")

    choice = input(
        "Create a temporary administrator? (y/n): "
    ).strip().lower()

    if choice != "y":
        return

    email = create_account_record(
        store, "admin", "CREATE DEMO ADMIN"
    )

    if email:
        record_event(
            store,
            email,
            "ADMIN_BOOTSTRAP",
            "administrator account"
        )


# =========================
# CREATE STAFF OR AUDITOR
# =========================

def create_staff_account(account, store, role):
    if account["role"] != "admin":
        print("Access denied.")
        return

    if role not in ("support", "auditor"):
        print("Invalid internal account role.")
        return

    email = create_account_record(
        store, role, f"CREATE {role.upper()} ACCOUNT"
    )

    if email:
        record_event(
            store,
            account["email"],
            "ACCOUNT_CREATED",
            f"{role}:{email}"
        )


# =========================
# ASSIGN SUPPORT CASES
# =========================

def assign_case(account, store):
    if account["role"] != "admin":
        print("Access denied.")
        return

    print("\n===== ASSIGN SUPPORT CASE =====")

    available = [
        case for case in store.support_cases.values()
        if case["status"] != "Resolved"
    ]

    if not available:
        print("No open cases to assign.")
        return

    for case in available:
        assignment = (
            case["assigned_staff_email"] or "Unassigned"
        )

        print(
            f"Case #{case['id']} | {case['status']} "
            f"| Assigned: {assignment}"
        )

    value = input("Case ID (0 to cancel): ").strip()

    if value == "0":
        return

    try:
        case_id = int(value)

    except ValueError:
        print("Invalid case ID.")
        return

    case = store.support_cases.get(case_id)

    if case is None or case["status"] == "Resolved":
        print("Case not available.")
        return

    email = input(
        "Support employee email: "
    ).strip().lower()

    staff = store.accounts.get(email)

    if (
        staff is None
        or staff["role"] != "support"
        or not staff.get("active", True)
    ):
        print("No active support employee with that email.")
        return

    case["assigned_staff_email"] = email

    record_event(
        store,
        account["email"],
        "CASE_ASSIGNED",
        f"case:{case_id} -> support:{email}"
    )

    print(f"Case #{case_id} assigned to {email}.")


# =========================
# ENABLE OR DISABLE ACCOUNTS
# =========================

def change_account_status(account, store):
    if account["role"] != "admin":
        print("Access denied.")
        return

    print("\n===== ACCOUNT STATUS =====")

    for email, user in store.accounts.items():
        state = (
            "Active" if user.get("active", True)
            else "Disabled"
        )

        print(f"{email} | {user['role']} | {state}")

    email = input(
        "Account email (0 to cancel): "
    ).strip().lower()

    if email == "0":
        return

    user = store.accounts.get(email)

    if user is None:
        print("Account not found.")
        return

    if user["role"] == "admin":
        print("Administrator accounts cannot be changed here.")
        return

    new_state = not user.get("active", True)
    action = "Enable" if new_state else "Disable"

    confirm = input(
        f"{action} this account? (y/n): "
    ).strip().lower()

    if confirm != "y":
        print("No change made.")
        return

    user["active"] = new_state

    record_event(
        store,
        account["email"],
        "ACCOUNT_ENABLED" if new_state else "ACCOUNT_DISABLED",
        f"account:{email}"
    )

    print(
        f"Account {email} is now "
        f"{'active' if new_state else 'disabled'}."
    )


# =========================
# ADMINISTRATOR MENU
# =========================

def admin_menu(account, store):
    if account["role"] != "admin":
        print("Access denied.")
        return

    while True:
        print("\n===== ADMINISTRATOR MENU =====")
        print("1. Create Support Employee")
        print("2. Create Auditor")
        print("3. Assign or Reassign Support Case")
        print("4. Enable or Disable Account")
        print("5. View Security Audit Events")
        print("6. Log Out")

        choice = input("Select an option: ").strip()

        if choice == "1":
            create_staff_account(account, store, "support")

        elif choice == "2":
            create_staff_account(account, store, "auditor")

        elif choice == "3":
            assign_case(account, store)

        elif choice == "4":
            change_account_status(account, store)

        elif choice == "5":
            audit_menu(account, store)

        elif choice == "6":
            print("Administrator logged out.")
            return

        else:
            print("Invalid selection.")
