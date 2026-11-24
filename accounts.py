
"""Marketplace accounts connected to Neon PostgreSQL."""

import hashlib
import hmac
import os
import uuid
import getpass

import psycopg2
from database import database_connection


# =========================
# PASSWORD HELPERS
# =========================

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes(salt),
        600000
    )


def verify_password(password, salt, stored_hash):
    attempted_hash = hash_password(password, salt)

    if isinstance(stored_hash, str):
        return hmac.compare_digest(
            attempted_hash.hex(),
            stored_hash
        )

    return hmac.compare_digest(
        attempted_hash,
        bytes(stored_hash)
    )


# =========================
# ACCOUNT REGISTRATION
# =========================

def register_account(store):
    print("\n=== Create Marketplace Account ===")

    # Collect private name
    while True:
        name = input("Enter your full name: ").strip()

        if 1 <= len(name) <= 80:
            break

        print("Name must be between 1 and 80 characters.")

    # Collect username and check Neon
    while True:
        username = input("Choose a username: ").strip()

        if not 3 <= len(username) <= 30:
            print("Username must be 3-30 characters.")
            continue

        if not all(
            ch.isascii() and (ch.isalnum() or ch == "_")
            for ch in username
        ):
            print("Use only letters, numbers, and underscores.")
            continue

        try:
            with database_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT 1
                        FROM profiles
                        WHERE LOWER(username) = LOWER(%s)
                        LIMIT 1
                        """,
                        (username,)
                    )
                    exists = cur.fetchone()

        except (psycopg2.Error, RuntimeError):
            print("Could not check username in Neon.")
            return

        if exists:
            print("That username is already taken.")
            continue

        break

    # Collect email and check Neon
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
            or any(ch.isspace() for ch in email)
        ):
            print("Please enter a valid email address.")
            continue

        if email in store.accounts:
            print("That email is already in use.")
            continue

        try:
            with database_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT 1
                        FROM users
                        WHERE LOWER(email) = %s
                        LIMIT 1
                        """,
                        (email,)
                    )
                    exists = cur.fetchone()

        except (psycopg2.Error, RuntimeError):
            print("Could not check email in Neon.")
            return

        if exists:
            print("An account with that email already exists.")
            continue

        break

    # Collect account type
    while True:
        print("\nAccount types:")
        print("1. Buyer")
        print("2. Seller")

        choice = input(
            "Choose account type (1 or 2): "
        ).strip()

        if choice == "1":
            role = "buyer"
            break

        elif choice == "2":
            role = "seller"
            break

        print("Invalid selection.")

    # Collect password
    while True:
        password = getpass.getpass(
            "Create a password (minimum 12 characters): "
        )

        if len(password) < 12:
            print("Password must be at least 12 characters.")
            continue

        confirm_password = getpass.getpass(
            "Confirm your password: "
        )

        if password != confirm_password:
            print("Passwords do not match. Try again.")
            continue

        break

    # Hash password
    salt = os.urandom(16)
    password_hash = hash_password(password, salt)

    # Generate UUIDs matching the database schema
    user_id = str(uuid.uuid4())
    profile_id = str(uuid.uuid4())

    # =========================
    # SAVE ACCOUNT AND PROFILE
    # =========================

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:

                # Insert private account
                cur.execute(
                    """
                    INSERT INTO users (
                        user_id,
                        email,
                        password_hash,
                        password_salt,
                        account_status,
                        created_at,
                        account_type,
                        private_name
                    )
                    VALUES (
                        %s, %s, %s, %s,
                        %s, NOW(), %s, %s
                    )
                    """,
                    (
                        user_id,
                        email,
                        password_hash.hex(),
                        psycopg2.Binary(salt),
                        "active",
                        role,
                        name
                    )
                )

                # Insert public profile
                cur.execute(
                    """
                    INSERT INTO profiles (
                        profile_id,
                        user_id,
                        username,
                        display_name,
                        bio,
                        created_at
                    )
                    VALUES (
                        %s, %s, %s, %s,
                        %s, NOW()
                    )
                    """,
                    (
                        profile_id,
                        user_id,
                        username,
                        username,
                        ""
                    )
                )

    
    except psycopg2.IntegrityError as error:
        print("\nDatabase rejected registration.")
        print("SQLSTATE:", error.pgcode)
        print("Constraint:", error.diag.constraint_name)
        return

    except psycopg2.Error as error:
        print("\nDatabase registration failed.")
        print("SQLSTATE:", error.pgcode)
        print("Error type:", type(error).__name__)
        return

    except RuntimeError:
        print("\nDatabase configuration error.")
        return


    # Keep temporary compatibility with existing CLI modules
    store.accounts[email] = {
        "user_id": user_id,
        "name": name,
        "email": email,
        "role": role,
        "salt": salt,
        "password_hash": password_hash,
        "active": True
    }

    store.profiles[email] = {
        "id": profile_id,
        "username": username,
        "display_name": username,
        "bio": ""
    }

    print("\nAccount created successfully in Neon!")
    print(f"Private Name: {name}")
    print(f"Username: {username}")
    print(f"Email: {email}")
    print(f"Account Type: {role.capitalize()}")
    print(f"Profile ID: {profile_id}")


# =========================
# ACCOUNT LOGIN
# =========================

def login(store):
    print("\n=== Marketplace Login ===")

    while True:
        email = input(
            "Enter your email (0 to return): "
        ).strip().lower()

        if email == "0":
            return None

        password = getpass.getpass("Enter your password: ")

        # Temporary local administrator/staff support
        local = store.accounts.get(email)

        if (
            local is not None
            and local["role"] in ("admin", "support", "auditor")
        ):
            if verify_password(
                password,
                local["salt"],
                local["password_hash"]
            ):
                if not local.get("active", True):
                    print("This account is disabled.")
                    return None

                print("\nLogin successful!")
                return local

            print("Invalid email or password.")
            continue

        # Retrieve registered account from Neon
        try:
            with database_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT
                            user_id,
                            email,
                            password_hash,
                            password_salt,
                            account_type,
                            account_status,
                            private_name
                        FROM users
                        WHERE LOWER(email) = %s
                        LIMIT 1
                        """,
                        (email,)
                    )

                    row = cur.fetchone()

                    profile = None

                    if row is not None:
                        cur.execute(
                            """
                            SELECT
                                profile_id,
                                username,
                                display_name,
                                bio
                            FROM profiles
                            WHERE user_id = %s
                            """,
                            (str(row[0]),)
                        )

                        profile = cur.fetchone()

        except (psycopg2.Error, RuntimeError):
            print("Could not check login with Neon.")
            return None

        if row is None:
            print("Invalid email or password.")
            continue

        (
            user_id,
            db_email,
            stored_hash,
            salt,
            role,
            status,
            private_name
        ) = row

        # Verify password against Neon record
        if salt is None or not verify_password(
            password, salt, stored_hash
        ):
            print("Invalid email or password.")
            continue

        if str(status).lower() != "active":
            print("This account is suspended or deactivated.")
            return None

        # Respect temporary local disabling until migrated
        if local is not None and not local.get("active", True):
            print("This account is disabled.")
            return None

        # Create authenticated account object
        account = {
            "user_id": str(user_id),
            "name": private_name or "Marketplace User",
            "email": db_email,
            "role": str(role).lower(),
            "salt": bytes(salt),
            "password_hash": bytes.fromhex(stored_hash),
            "active": True
        }

        # Temporary compatibility for remaining features
        store.accounts[db_email] = account

        if profile is not None:
            store.profiles[db_email] = {
                "id": str(profile[0]),
                "username": profile[1],
                "display_name": profile[2],
                "bio": profile[3] or ""
            }

        print("\nLogin successful!")

        if profile is not None:
            print(f"Welcome, {profile[2]}!")
        else:
            print(f"Welcome, {account['name']}!")

        return account
