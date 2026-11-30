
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
                        FROM public.profiles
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

    # Collect email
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

        # Email uniqueness is enforced by the database.
        # We no longer query the protected users table directly.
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

    # Generate UUIDs
    user_id = str(uuid.uuid4())
    profile_id = str(uuid.uuid4())

    # =========================
    # SAVE ACCOUNT USING SQL FUNCTION
    # =========================

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT user_id, profile_id
                    FROM public.register_marketplace_user(
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s
                    );
                    """,
                    (
                        user_id,
                        profile_id,
                        email,
                        password_hash.hex(),
                        psycopg2.Binary(salt),
                        role,
                        name,
                        username,
                        username,
                        ""
                    )
                )

                result = cur.fetchone()

                if result is None:
                    raise RuntimeError(
                        "Registration function returned no result."
                    )

                user_id = str(result[0])
                profile_id = str(result[1])

    except psycopg2.IntegrityError as error:
        print("\nDatabase rejected registration.")

        if error.diag.constraint_name:
            print("Constraint:", error.diag.constraint_name)
        else:
            print("The email or username may already be in use.")

        return

    except psycopg2.Error as error:
        print("\nDatabase registration failed.")
        print("SQLSTATE:", error.pgcode)
        print("Error type:", type(error).__name__)
        return

    except RuntimeError as error:
        print("\nRegistration error:", error)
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

        # Retrieve account and profile using restricted SQL function
        try:
            with database_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT *
                        FROM public.get_login_account(%s);
                        """,
                        (email,)
                    )

                    row = cur.fetchone()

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
            private_name,
            profile_id,
            username,
            display_name,
            bio
        ) = row

        # Verify password against Neon record
        if salt is None or not verify_password(
            password, salt, stored_hash
        ):
            print("Invalid email or password.")
            continue

        # Check account status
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

        if profile_id is not None:
            store.profiles[db_email] = {
                "id": str(profile_id),
                "username": username,
                "display_name": display_name,
                "bio": bio or ""
            }

        print("\nLogin successful!")

        if display_name:
            print(f"Welcome, {display_name}!")
        else:
            print(f"Welcome, {account['name']}!")

        return account
