
"""Register buyers/sellers and verify their demo passwords."""

import hashlib
import hmac
import os
from getpass import getpass


def register_account(store):
    print("\n===== REGISTER ACCOUNT =====")

    while True:
        name = input("Enter your name: ").strip()

        if name:
            break

        print("Name cannot be empty.")

    while True:
        email = input("Enter your email: ").strip().lower()
        parts = email.split("@")

        if (
            len(parts) != 2
            or not parts[0]
            or "." not in parts[1]
            or " " in email
        ):
            print("Invalid email. Please try again.")

        elif email in store.accounts:
            print("This email is already registered.")

        else:
            break

    while True:
        print("\nSelect account type:")
        print("1. Buyer")
        print("2. Seller")

        choice = input("Select an option: ").strip()

        if choice == "1":
            role = "buyer"
            break

        elif choice == "2":
            role = "seller"
            break

        print("Invalid selection.")

    while True:
        password = getpass("Create a password: ")

        if len(password) < 12:
            print("Password must be at least 12 characters.")
            print("Please try again.")
            continue

        confirm = getpass("Confirm password: ")

        if password != confirm:
            print("Passwords do not match. Try again.")
            continue

        break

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
    }

    print("\nAccount created successfully!")
    print(f"Welcome, {name}!")
    print(f"Account type: {role.capitalize()}")


def login(store):
    print("\n===== LOG IN =====")

    while True:
        email = input(
            "Enter email (or 0 to return): "
        ).strip().lower()

        if email == "0":
            return None

        password = getpass("Enter password: ")
        account = store.accounts.get(email)

        if account is not None:
            entered_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                account["salt"],
                600000
            )

            if hmac.compare_digest(
                entered_hash,
                account["password_hash"]
            ):
                if not account.get("active", True):
                    print("\nThis account is disabled.")
                    return None

                print("\nLogin successful!")
                print(f"Welcome back, {account['name']}!")
                return account

        print("\nIncorrect email or password.")
        print("Please try again.")
