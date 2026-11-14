
"""Register marketplace users and verify their passwords."""

import hashlib
import hmac
import os
from getpass import getpass


# =========================
# ACCOUNT REGISTRATION
# =========================

def register_account(store):
    print("\n===== REGISTER ACCOUNT =====")

    # Get user's private name
    while True:
        name = input("Enter your name: ").strip()

        if name:
            break

        print("Name cannot be empty. Please try again.")

    # Get email address
    while True:
        email = input("Enter your email: ").strip().lower()
        parts = email.split("@")

        if (
            len(parts) != 2
            or not parts[0]
            or not parts[1]
            or "." not in parts[1]
            or parts[1].startswith(".")
            or parts[1].endswith(".")
            or any(character.isspace() for character in email)
        ):
            print("Invalid email. Please try again.")

        elif email in store.accounts:
            print("This email is already registered.")

        else:
            break

    # Select account type
    # Users cannot register as admin, support, or auditor
    while True:
        print("\nSelect account type:")
        print("1. Buyer")
        print("2. Seller")

        choice = input("Select an option (1-2): ").strip()

        if choice == "1":
            role = "buyer"
            break

        elif choice == "2":
            role = "seller"
            break

        else:
            print("Invalid selection. Please try again.")

    # Create password
    while True:
        password = getpass("Create a password: ")

        if len(password) < 12:
            print("\nPassword must be at least 12 characters.")
            print("Please try again.\n")
            continue

        confirm = getpass("Confirm password: ")

        if password != confirm:
            print("\nPasswords do not match.")
            print("Please try again.\n")
            continue

        break

    # Generate random salt
    salt = os.urandom(16)

    # Hash password securely
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    # =========================
    # STORE PRIVATE ACCOUNT
    # =========================

    store.accounts[email] = {
        "name": name,
        "email": email,
        "role": role,
        "salt": salt,
        "password_hash": password_hash,
        "active": True
    }

    # =========================
    # CREATE PUBLIC PROFILE
    # =========================

    profile_id = store.next_profile_id
    store.next_profile_id += 1

    store.profiles[email] = {
        "id": profile_id,
        "display_name": f"Marketplace Member {profile_id}",
        "bio": ""
    }

    # Registration successful
    print("\nAccount created successfully!")
    print(f"Welcome, {name}!")
    print(f"Account type: {role.capitalize()}")

    print("\nYour public profile has been created.")
    print(f"Profile ID: {profile_id}")
    print(f"Public Name: Marketplace Member {profile_id}")
    print("You can customize your public profile after logging in.")


# =========================
# ACCOUNT LOGIN
# =========================

def login(store):
    print("\n===== LOG IN =====")

    while True:
        email = input(
            "Enter email (or 0 to return): "
        ).strip().lower()

        if email == "0":
            return None

        password = getpass("Enter password: ")

        # Look up existing account
        account = store.accounts.get(email)

        if account is not None:

            # Hash entered password using stored salt
            entered_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                account["salt"],
                600000
            )

            # Compare entered hash against stored hash
            if hmac.compare_digest(
                entered_hash,
                account["password_hash"]
            ):

                # Check if administrator disabled account
                if not account.get("active", True):
                    print("\nThis account is disabled.")
                    print("Please contact support.")
                    return None

                # Successful login
                print("\nLogin successful!")
                print(f"Welcome back, {account['name']}!")
                print(f"Account type: {account['role'].capitalize()}")

                return account

        # Invalid login
        print("\nIncorrect email or password.")
        print("Please try again.\n")

