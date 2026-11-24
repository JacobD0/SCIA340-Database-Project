
"""Register marketplace users and verify their passwords."""

import hashlib
import hmac
import os
import getpass


def register_account(store):
    print("\n=== Create Marketplace Account ===")

    # Collect private name
    name = input("Enter your full name: ").strip()

    while not name:
        print("Name cannot be empty.")
        name = input("Enter your full name: ").strip()

    # Collect username
    username = input("Choose a username: ").strip()

    while not username:
        print("Username cannot be empty.")
        username = input("Choose a username: ").strip()

    # Check whether username is already taken
    while any(
        profile["username"].lower() == username.lower()
        for profile in store.profiles.values()
    ):
        print("That username is already taken.")
        username = input("Choose another username: ").strip()

        while not username:
            print("Username cannot be empty.")
            username = input("Choose a username: ").strip()

    # Collect email
    email = input("Enter your email: ").strip().lower()

    while "@" not in email or "." not in email.split("@")[-1]:
        print("Please enter a valid email address.")
        email = input("Enter your email: ").strip().lower()

    while email in store.accounts:
        print("An account with that email already exists.")
        email = input("Enter another email: ").strip().lower()

    # Collect account type
    print("\nAccount types:")
    print("1. Buyer")
    print("2. Seller")

    role = input("Choose account type (1 or 2): ").strip()

    while role not in ("1", "2"):
        print("Invalid selection.")
        role = input("Choose account type (1 or 2): ").strip()

    role = "buyer" if role == "1" else "seller"

    # Collect password
    password = getpass.getpass("Create a password (minimum 12 characters): ")

    while len(password) < 12:
        print("Password must be at least 12 characters.")
        password = getpass.getpass("Create a password: ")

    confirm_password = getpass.getpass("Confirm your password: ")

    while password != confirm_password:
        print("Passwords do not match. Try again.")
        password = getpass.getpass("Create a password: ")
        confirm_password = getpass.getpass("Confirm your password: ")

    # Hash password using PBKDF2
    salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    # Store account
    store.accounts[email] = {
        "name": name,
        "email": email,
        "role": role,
        "salt": salt,
        "password_hash": password_hash,
        "active": True
    }

    # Generate profile
    profile_id = store.next_profile_id
    store.next_profile_id += 1

    store.profiles[email] = {
        "id": profile_id,
        "username": username,
        "display_name": username,
        "bio": ""
    }

    print("\nAccount created successfully!")
    print(f"Private Name: {name}")
    print(f"Username: {username}")
    print(f"Email: {email}")
    print(f"Account Type: {role.capitalize()}")
    print(f"Profile ID: {profile_id}")


def login(store):
    print("\n=== Marketplace Login ===")

    email = input("Enter your email: ").strip().lower()
    password = getpass.getpass("Enter your password: ")

    account = store.accounts.get(email)

    if account is None:
        print("Invalid email or password.")
        return None

    # Recalculate password hash
    attempted_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        account["salt"],
        600000
    )

    # Compare password hashes safely
    if not hmac.compare_digest(
        attempted_hash,
        account["password_hash"]
    ):
        print("Invalid email or password.")
        return None

    # Check account status
    if not account["active"]:
        print("This account has been suspended or deactivated.")
        return None

    print("\nLogin successful!")

    profile = store.profiles.get(email)

    if profile:
        print(f"Welcome, {profile['display_name']}!")

    return account
