
"""Reviews for individual products in completed orders."""

import psycopg2

from database import database_connection
from listings import refresh_listings


# =========================
# CHECK REVIEW ELIGIBILITY
# =========================

def get_eligible_items(user_id):
    """Return completed order items that have not been reviewed."""

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        oi.order_item_id::text,
                        oi.order_id::text,
                        oi.listing_id::text,
                        oi.seller_id::text,
                        l.title
                    FROM public.order_items AS oi
                    JOIN public.orders AS o
                        ON o.order_id = oi.order_id
                    JOIN public.listings AS l
                        ON l.listing_id = oi.listing_id
                    WHERE o.buyer_id = %s::uuid
                      AND o.order_status = 'completed'
                      AND NOT EXISTS (
                          SELECT 1
                          FROM public.reviews AS r
                          WHERE r.order_item_id = oi.order_item_id
                      )
                    ORDER BY o.created_at DESC
                """, (user_id,))

                return cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print("Unable to load eligible products from Neon.")
        return None


# =========================
# WRITE PRODUCT REVIEW
# =========================

def write_review(account, store):
    if account.get("role") != "buyer":
        print("Only buyers can write reviews.")
        return

    user_id = account.get("user_id")

    if not user_id:
        print("Buyer account must be stored in Neon first.")
        return

    eligible = get_eligible_items(user_id)

    if eligible is None:
        return

    if not eligible:
        print("\nNo completed products available for review.")
        return

    print("\n===== WRITE A REVIEW =====")
    print("\nEligible Products:")

    for number, item in enumerate(eligible, 1):
        print(f"{number}. {item[4]} (Order #{item[1]})")

    while True:
        value = input(
            "Select product to review (0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            selection = int(value)
        except ValueError:
            print("Enter a valid number.")
            continue

        if 1 <= selection <= len(eligible):
            break

        print("Invalid selection.")

    order_item_id, order_id, listing_id, seller_id, product_name = (
        eligible[selection - 1]
    )

    # Select rating
    while True:
        value = input("Rating (1-5): ").strip()

        try:
            rating = int(value)
        except ValueError:
            print("Enter a number from 1 to 5.")
            continue

        if 1 <= rating <= 5:
            break

        print("Rating must be between 1 and 5.")

    # Enter review text
    while True:
        review_text = input(
            "Write your review (max 500 characters): "
        ).strip()

        if (
            not review_text
            or len(review_text) > 500
            or any(
                ord(ch) < 32 or ord(ch) == 127
                for ch in review_text
            )
        ):
            print("Enter 1-500 printable characters.")
            continue

        break

    # Verify eligibility again before saving
    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO public.reviews (
                        order_item_id,
                        buyer_id,
                        seller_id,
                        rating,
                        review_text
                    )
                    SELECT
                        oi.order_item_id,
                        o.buyer_id,
                        oi.seller_id,
                        %s,
                        %s
                    FROM public.order_items AS oi
                    JOIN public.orders AS o
                        ON o.order_id = oi.order_id
                    WHERE oi.order_item_id = %s::uuid
                      AND o.buyer_id = %s::uuid
                      AND o.order_status = 'completed'
                      AND NOT EXISTS (
                          SELECT 1
                          FROM public.reviews AS r
                          WHERE r.order_item_id = oi.order_item_id
                      )
                    ON CONFLICT (order_item_id) DO NOTHING
                """, (
                    rating,
                    review_text,
                    order_item_id,
                    user_id
                ))

                saved = cur.rowcount

    except psycopg2.IntegrityError as error:
        print("\nNeon rejected the review.")
        print("Constraint:", error.diag.constraint_name)
        return

    except (psycopg2.Error, RuntimeError) as error:
        print("\nUnable to save the review to Neon.")
        print("Database error:", error)
        return

    if saved == 0:
        print("\nThis product is no longer eligible for review.")
        return

    print("\nReview submitted successfully!")
    print(f"Product: {product_name}")
    print(f"Rating: {rating}/5")


# =========================
# VIEW PRODUCT REVIEWS
# =========================

def view_product_reviews(account, store):
    user_id = account.get("user_id")

    if not user_id:
        print("Account must be stored in Neon first.")
        return

    if not refresh_listings(store, user_id):
        return

    print("\n===== VIEW PRODUCT REVIEWS =====")

    if not store.listings:
        print("No products available.")
        return

    for listing in store.listings.values():
        print(
            f"ID: {listing['id']} | {listing['name']}"
        )

    while True:
        value = input(
            "Enter Listing ID (0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            listing_number = int(value)
        except ValueError:
            print("Enter a valid Listing ID.")
            continue

        listing = store.listings.get(listing_number)

        if listing is not None:
            break

        print("Listing not found.")

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        r.rating,
                        r.review_text,
                        r.created_at,
                        COALESCE(p.username, 'Buyer')
                    FROM public.reviews AS r
                    JOIN public.order_items AS oi
                        ON oi.order_item_id = r.order_item_id
                    LEFT JOIN public.profiles AS p
                        ON p.user_id = r.buyer_id
                    WHERE oi.listing_id = %s::uuid
                    ORDER BY r.created_at DESC
                """, (listing["database_id"],))

                product_reviews = cur.fetchall()

    except (psycopg2.Error, RuntimeError) as error:
        print("\nUnable to load product reviews from Neon.")
        print("Database error:", error)
        return

    print(f"\n===== REVIEWS FOR {listing['name']} =====")

    if not product_reviews:
        print("No reviews for this product yet.")
        return

    total_rating = sum(
        review[0] for review in product_reviews
    )

    average = total_rating / len(product_reviews)

    print(f"Average Rating: {average:.1f}/5")
    print(f"Total Reviews: {len(product_reviews)}")

    for rating, review_text, created_at, username in product_reviews:
        print("--------------------------------")
        print(f"Rating: {rating}/5")
        print(f"Buyer: {username}")
        print("Verified purchase")
        print(f"Date: {created_at}")
        print(f"Review: {review_text}")


# =========================
# BUYER REVIEW MENU
# =========================

def reviews_menu(account, store):
    if account.get("role") != "buyer":
        print("Buyer review menu access denied.")
        return

    while True:
        print("\n===== PRODUCT REVIEWS =====")
        print("1. Write a Review")
        print("2. View Product Reviews")
        print("3. Return to Buyer Menu")

        choice = input("Select an option: ").strip()

        if choice == "1":
            write_review(account, store)

        elif choice == "2":
            view_product_reviews(account, store)

        elif choice == "3":
            return

        else:
            print("Invalid selection.")
