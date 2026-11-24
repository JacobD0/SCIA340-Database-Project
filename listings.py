
"""Marketplace product listings stored in Neon PostgreSQL."""

import psycopg2
from psycopg2 import sql

from database import database_connection
from helpers import ask_price, ask_quantity


# =========================
# LOAD LISTINGS FROM NEON
# =========================

def refresh_listings(store):
    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        l.listing_id::text,
                        l.seller_id::text,
                        u.email,
                        l.title,
                        COALESCE(l.description, ''),
                        c.category_name,
                        l.price,
                        l.quantity
                    FROM public.listings AS l
                    JOIN public.users AS u
                        ON u.user_id = l.seller_id
                    JOIN public.categories AS c
                        ON c.category_id = l.category_id
                    WHERE l.listing_status = 'active'
                    ORDER BY l.created_at, l.listing_id
                """)

                rows = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print("Unable to load listings from Neon.")
        return False

    # Temporary menu numbers mapped to permanent UUIDs
    store.listings = {}

    for number, row in enumerate(rows, start=1):
        store.listings[number] = {
            "id": number,
            "database_id": row[0],
            "seller_id": row[1],
            "seller_email": row[2],
            "name": row[3],
            "description": row[4],
            "category": row[5],
            "price": row[6],
            "quantity": row[7]
        }

    return True


# =========================
# LOAD APPROVED CATEGORIES
# =========================

def choose_database_category():
    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT category_id::text, category_name
                    FROM public.categories
                    ORDER BY category_name
                """)

                categories = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print("Unable to load categories from Neon.")
        return None

    if not categories:
        print("No approved categories exist in Neon.")
        return None

    while True:
        print("\nApproved Categories:")

        for number, (_, name) in enumerate(categories, start=1):
            print(f"{number}. {name}")

        choice = input(
            "Select category (0 to cancel): "
        ).strip()

        if choice == "0":
            return None

        try:
            number = int(choice)
        except ValueError:
            number = -1

        if 1 <= number <= len(categories):
            return categories[number - 1][0]

        print("Invalid category selection.")


# =========================
# BROWSE PRODUCT LISTINGS
# =========================

def browse_listings(store, seller_email=None):
    if not refresh_listings(store):
        return False

    print("\n========== PRODUCT LISTINGS ==========")

    found = False

    for listing in store.listings.values():

        if seller_email is not None:
            if listing["seller_email"] != seller_email:
                continue

        found = True

        print("--------------------------------------")
        print(f"Listing ID: {listing['id']}")
        print(f"Product: {listing['name']}")
        print(f"Description: {listing['description']}")
        print(f"Category: {listing['category']}")
        print(f"Price: ${listing['price']:.2f}")
        print(f"Available: {listing['quantity']}")

    if not found:
        print("No products available.")

    print("======================================")
    return True


# =========================
# CREATE PRODUCT LISTING
# =========================

def create_listing(account, store):
    if (
        account.get("role") != "seller"
        or not account.get("active", True)
    ):
        print("Only active sellers can create listings.")
        return

    if not account.get("user_id"):
        print("Seller account must be stored in Neon first.")
        return

    print("\n===== CREATE PRODUCT LISTING =====")

    while True:
        name = input("Product name: ").strip()

        if 1 <= len(name) <= 100:
            break

        print("Name must be 1-100 characters.")

    while True:
        description = input("Description: ").strip()

        if 1 <= len(description) <= 500:
            break

        print("Description must be 1-500 characters.")

    category_id = choose_database_category()

    if category_id is None:
        return

    price = ask_price("Product price ($): ")

    quantity = ask_quantity(
        "Available quantity: ",
        minimum=1
    )

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO public.listings (
                        seller_id,
                        category_id,
                        title,
                        description,
                        price,
                        quantity
                    )
                    VALUES (
                        %s::uuid,
                        %s::uuid,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    RETURNING listing_id::text
                """, (
                    account["user_id"],
                    category_id,
                    name,
                    description,
                    price,
                    quantity
                ))

                new_uuid = cur.fetchone()[0]

    except psycopg2.IntegrityError as error:
        print("\nNeon rejected the listing.")
        print("Constraint:", error.diag.constraint_name)
        return

    except (psycopg2.Error, RuntimeError):
        print("\nUnable to save listing to Neon.")
        return

    print("\nProduct saved successfully in Neon!")
    print(f"Product: {name}")
    print(f"Price: ${price:.2f}")
    print(f"Quantity: {quantity}")

    # Reload the listings to find the displayed menu number
    if refresh_listings(store):
        for listing in store.listings.values():
            if listing["database_id"] == new_uuid:
                print(f"Listing ID: {listing['id']}")
                break


# =========================
# EDIT PRODUCT LISTING
# =========================

def edit_listing(account, store):
    if (
        account.get("role") != "seller"
        or not account.get("active", True)
    ):
        print("Only active sellers can edit listings.")
        return

    if not account.get("user_id"):
        print("Seller account must be stored in Neon first.")
        return

    print("\n===== EDIT PRODUCT LISTING =====")

    if not browse_listings(store, account["email"]):
        return

    while True:
        value = input(
            "Listing ID to edit (0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            listing_number = int(value)

        except ValueError:
            print("Enter a valid listing ID.")
            continue

        listing = store.listings.get(listing_number)

        if (
            listing is None
            or listing["seller_id"] != account["user_id"]
        ):
            print("Listing not found or not owned by you.")
            continue

        break

    while True:
        print("\n===== EDIT LISTING =====")
        print(f"Product: {listing['name']}")
        print("1. Change Product Name")
        print("2. Change Description")
        print("3. Change Category")
        print("4. Change Price")
        print("5. Change Quantity")
        print("6. Finish Editing")

        choice = input("Select an option (1-6): ").strip()

        if choice == "6":
            return

        # Only fixed, approved database columns can be changed
        columns = {
            "1": ("title", "name"),
            "2": ("description", "description"),
            "3": ("category_id", "category"),
            "4": ("price", "price"),
            "5": ("quantity", "quantity")
        }

        if choice not in columns:
            print("Invalid selection.")
            continue

        db_column, local_column = columns[choice]

        if choice in ("1", "2"):
            maximum = 100 if choice == "1" else 500

            while True:
                new_value = input("New text: ").strip()

                if 1 <= len(new_value) <= maximum:
                    break

                print(f"Enter 1-{maximum} characters.")

        elif choice == "3":
            new_value = choose_database_category()

            if new_value is None:
                continue

        elif choice == "4":
            new_value = ask_price("New price ($): ")

        else:
            new_value = ask_quantity(
                "New quantity: ",
                minimum=0
            )

        # Safely construct SQL with an allowlisted identifier
        query = sql.SQL("""
            UPDATE public.listings
            SET {column} = %s
            WHERE listing_id = %s::uuid
              AND seller_id = %s::uuid
              AND listing_status = 'active'
            RETURNING listing_id
        """).format(
            column=sql.Identifier(db_column)
        )

        try:
            with database_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        query,
                        (
                            new_value,
                            listing["database_id"],
                            account["user_id"]
                        )
                    )

                    updated = cur.fetchone()

        except psycopg2.IntegrityError as error:
            print("Neon rejected the change.")
            print("Constraint:", error.diag.constraint_name)
            continue

        except (psycopg2.Error, RuntimeError):
            print("Unable to save the change to Neon.")
            continue

        if updated is None:
            print("Listing unavailable or access denied.")
            return

        if choice == "3":
            old_uuid = listing["database_id"]

            if not refresh_listings(store):
                return

            listing = next(
                (
                    item
                    for item in store.listings.values()
                    if item["database_id"] == old_uuid
                ),
                listing
            )

        else:
            listing[local_column] = new_value

        print("\nListing updated successfully in Neon!")
