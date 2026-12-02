"""Marketplace registration and login using Neon.

Buyers/sellers use PBKDF2 authentication. Internal users
(admin/support/auditor) authenticate through PostgreSQL
and receive a 30-minute database-backed session token.
"""

import getpass
import hashlib
import hmac
import os
import uuid

import psycopg2
from database import database_connection


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes(salt),
        600000
    )


def verify_password(password, salt, stored_hash):
    attempt = hash_password(password, salt)

    if isinstance(stored_hash, str):
        return hmac.compare_digest(
            attempt.hex(),
            stored_hash
        )

    return hmac.compare_digest(
        attempt,
        bytes(stored_hash)
    )


def register_account(store):
    print("\n=== Create Marketplace Account ===")

    while True:
        name = input("Enter your full name: ").strip()
        if 1 <= len(name) <= 80:
            break
        print("Name must be 1-80 characters.")

    while True:
        username = input("Choose a username: ").strip()

        valid = (
            3 <= len(username) <= 30
            and all(
                c.isascii() and (c.isalnum() or c == "_")
                for c in username
            )
        )

        if not valid:
            print("Use 3-30 letters, numbers, and underscores.")
            continue

        try:
            with database_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT 1
                        FROM public.profiles
                        WHERE lower(username) = lower(%s)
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
        else:
            break

    while True:
        email = input("Enter your email: ").strip().lower()
        parts = email.split("@")

        valid = (
            len(parts) == 2
            and parts[0]
            and "." in parts[1]
            and not parts[1].startswith(".")
            and not parts[1].endswith(".")
            and not any(ch.isspace() for ch in email)
        )

        if valid:
            break

        print("Please enter a valid email address.")

    while True:
        print("\n1. Buyer")
        print("2. Seller")

        value = input("Choose account type (1-2): ").strip()

        if value in ("1", "2"):
            role = "buyer" if value == "1" else "seller"
            break

        print("Invalid selection.")

    while True:
        password = getpass.getpass(
            "Create a password (minimum 12 characters): "
        )

        if len(password) < 12:
            print("Password must be at least 12 characters.")
            continue

        if getpass.getpass("Confirm your password: ") == password:
            break

        print("Passwords do not match. Try again.")

    salt = os.urandom(16)
    password_hash = hash_password(password, salt)
    del password

    user_id = str(uuid.uuid4())
    profile_id = str(uuid.uuid4())

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT user_id, profile_id
                    FROM public.register_marketplace_user(
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s
                    )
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
                        "Registration returned no result."
                    )

                user_id = str(result[0])
                profile_id = str(result[1])

    except psycopg2.IntegrityError:
        print(
            "Registration rejected. Email or username "
            "may already be in use."
        )
        return

    except (psycopg2.Error, RuntimeError):
        print(
            "Registration failed. "
            "Check Neon permissions and constraints."
        )
        return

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
    print(f"Username: {username}")
    print(f"Email: {email}")
    print(f"Account Type: {role.capitalize()}")


def login(store):
    print("\n=== Marketplace Login ===")

    while True:
        email = input(
            "Enter your email (0 to return): "
        ).strip().lower()

        if email == "0":
            return None

        password = getpass.getpass("Enter your password: ")

        try:
            with database_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT * FROM public.get_login_account(%s)",
                        (email,)
                    )
                    row = cur.fetchone()

        except (psycopg2.Error, RuntimeError):
            print("Could not check login with Neon.")
            return None

        if row is not None:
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

            if salt is None or not verify_password(
                password,
                salt,
                stored_hash
            ):
                print("Invalid email or password.")
                continue

            if str(status).lower() != "active":
                print("This account is suspended or deactivated.")
                return None

            account = {
                "user_id": str(user_id),
                "name": private_name or "Marketplace User",
                "email": db_email,
                "role": str(role).lower(),
                "salt": bytes(salt),
                "password_hash": bytes.fromhex(stored_hash),
                "active": True
            }

            store.accounts[db_email] = account

            if profile_id is not None:
                store.profiles[db_email] = {
                    "id": str(profile_id),
                    "username": username,
                    "display_name": display_name,
                    "bio": bio or ""
                }

            print("\nLogin successful!")
            print(
                f"Welcome, {display_name or account['name']}!"
            )
            return account

        try:
            with database_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT
                            user_id::text,
                            account_type,
                            private_name,
                            session_token
                        FROM public.internal_login(%s, %s)
                        """,
                        (email, password)
                    )
                    internal = cur.fetchone()

        except (psycopg2.Error, RuntimeError):
            print(
                "Internal account sign-in unavailable. "
                "Check the Step 2B SQL migration."
            )
            return None

        finally:
            del password

        if internal is None:
            print("Invalid email or password.")
            continue

        user_id, role, name, token = internal

        print("\nInternal account login successful!")

        return {
            "user_id": user_id,
            "name": name,
            "email": email,
            "role": role,
            "active": True,
            "session_token": token
        }


def logout_internal(account):
    token = account.get("session_token")

    if not token:
        return

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT public.internal_logout(%s)",
                    (token,)
                )

    except (psycopg2.Error, RuntimeError):
        print(
            "Session logout failed; "
            "the token will expire automatically."
        )

    finally:
        account["session_token"] = None