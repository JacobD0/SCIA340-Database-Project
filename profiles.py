"""Public and private profile operations backed by Neon."""

import psycopg2

from database import database_connection
from listings import refresh_listings


def _load_profile(user_id, viewer_id=None):
    with database_connection(user_id=viewer_id) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    profile_id::text,
                    username,
                    COALESCE(display_name, username),
                    COALESCE(bio, '')
                FROM public.profiles
                WHERE user_id = %s::uuid
                """,
                (user_id,)
            )
            return cur.fetchone()


def view_my_profile(account, store):
    if account.get("role") not in ("buyer", "seller"):
        print("Access denied.")
        return

    user_id = account.get("user_id")

    if not user_id:
        print("Account not found in Neon.")
        return

    try:
        profile = _load_profile(
            user_id,
            viewer_id=user_id
        )

    except (psycopg2.Error, RuntimeError):
        print("Unable to retrieve your profile from Neon.")
        return

    if profile is None:
        print("Profile not found.")
        return

    profile_id, username, display_name, bio = profile

    print("\n===== MY PROFILE =====")

    print("\n--- PRIVATE INFORMATION ---")
    print(f"Name: {account['name']}")
    print(f"Login Email: {account['email']}")
    print(f"Account Type: {account['role'].capitalize()}")

    print("\n--- PUBLIC INFORMATION ---")
    print(f"Username: {username}")
    print(f"Display Name: {display_name}")
    print(f"Bio: {bio or 'Not set'}")

    print(
        "\nPrivate account information is not "
        "included in public profiles."
    )


def edit_my_profile(account, store):
    if account.get("role") not in ("buyer", "seller"):
        print("Access denied.")
        return

    user_id = account.get("user_id")

    if not user_id:
        print("Account not found in Neon.")
        return

    while True:
        print("\n===== EDIT PUBLIC PROFILE =====")
        print("1. Change Username")
        print("2. Change Biography")
        print("3. Return to Profile Menu")

        choice = input("Select an option: ").strip()

        if choice == "3":
            return

        elif choice == "1":
            username = input(
                "New username (3-30 characters, 0 to cancel): "
            ).strip()

            if username == "0":
                continue

            valid = (
                3 <= len(username) <= 30
                and all(
                    c.isascii() and (c.isalnum() or c == "_")
                    for c in username
                )
            )

            if not valid:
                print(
                    "Use 3-30 letters, numbers, and underscores."
                )
                continue

            query = """
                UPDATE public.profiles
                SET username = %s,
                    display_name = %s
                WHERE user_id = %s::uuid
                RETURNING profile_id
            """

            params = (
                username,
                username,
                user_id
            )

            changed = "Username"

        elif choice == "2":
            bio = input(
                "New bio (max 250 characters, blank to clear): "
            ).strip()

            valid = (
                len(bio) <= 250
                and all(
                    ord(c) >= 32 and ord(c) != 127
                    for c in bio
                )
            )

            if not valid:
                print("Enter up to 250 printable characters.")
                continue

            query = """
                UPDATE public.profiles
                SET bio = %s
                WHERE user_id = %s::uuid
                RETURNING profile_id
            """

            params = (
                bio,
                user_id
            )

            changed = "Biography"

        else:
            print("Invalid selection.")
            continue

        try:
            with database_connection(user_id=user_id) as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    result = cur.fetchone()

        except psycopg2.IntegrityError:
            print(
                "That username is already taken "
                "or the update was rejected."
            )
            continue

        except (psycopg2.Error, RuntimeError):
            print(
                "Neon rejected the change. "
                "Check profile grants and RLS."
            )
            continue

        if result is None:
            print("Profile not found or update not authorized.")
            continue

        print(f"{changed} updated successfully in Neon!")


def view_seller_profile(store, account=None):
    viewer_id = (
        account.get("user_id")
        if account
        else None
    )

    if not refresh_listings(store, viewer_id):
        return

    print("\n===== PUBLIC SELLER PROFILES =====")

    if not store.listings:
        print("No seller listings available.")
        return

    print("\nAvailable Products:")

    for listing in store.listings.values():
        print(
            f"Listing #{listing['id']} - {listing['name']}"
        )

    while True:
        value = input(
            "\nEnter Listing ID (0 to return): "
        ).strip()

        if value == "0":
            return

        try:
            listing_number = int(value)
        except ValueError:
            print("Enter a valid listing ID.")
            continue

        listing = store.listings.get(listing_number)

        if listing is None:
            print("Listing not found.")
            continue

        break

    try:
        profile = _load_profile(
            listing["seller_id"],
            viewer_id=viewer_id
        )

    except (psycopg2.Error, RuntimeError):
        print(
            "Unable to retrieve public seller profile from Neon."
        )
        return

    if profile is None:
        print("Public seller profile unavailable.")
        return

    profile_id, username, display_name, bio = profile

    print("\n===== SELLER PUBLIC PROFILE =====")
    print(f"Seller: {display_name}")
    print(f"Username: {username}")
    print(f"Bio: {bio or 'No biography'}")
    print(f"Product: {listing['name']}")
    print("================================")


def profiles_menu(account, store):
    if account.get("role") not in ("buyer", "seller"):
        print("Profile access denied.")
        return

    while True:
        print("\n===== PROFILE MENU =====")
        print("1. View My Profile")
        print("2. Edit My Public Profile")
        print("3. View Seller Public Profile")
        print("4. Return to Previous Menu")

        choice = input("Select an option (1-4): ").strip()

        if choice == "1":
            view_my_profile(account, store)

        elif choice == "2":
            edit_my_profile(account, store)

        elif choice == "3":
            view_seller_profile(
                store,
                account=account
            )

        elif choice == "4":
            return

        else:
            print("Invalid selection.")