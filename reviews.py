
"""Neon-backed product reviews for completed marketplace orders."""

import psycopg2

from database import database_connection


# =========================
# GET ELIGIBLE ITEMS
# =========================

def get_eligible_items(user_id):
    """Return completed order items the buyer has not reviewed."""

    with database_connection(user_id=user_id) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    oi.order_item_id::text,
                    o.order_id::text,
                    l.title,
                    oi.quantity,
                    oi.unit_price
                FROM public.orders AS o
                JOIN public.order_items AS oi
                    ON oi.order_id = o.order_id
                JOIN public.listings AS l
                    ON l.listing_id = oi.listing_id
                WHERE o.buyer_id = %s::uuid
                  AND lower(o.order_status) = 'completed'
                  AND NOT EXISTS (
                      SELECT 1
                      FROM public.reviews AS r
                      WHERE r.order_item_id = oi.order_item_id
                  )
                ORDER BY o.created_at DESC
            """, (user_id,))

            return cur.fetchall()


# =========================
# WRITE A REVIEW
# =========================

def write_review(account, store):
    """Allow a buyer to review an item from a completed order."""

    if account.get("role") != "buyer":
        print("Only buyers can write product reviews.")
        return

    user_id = account.get("user_id")

    if not user_id:
        print("Account must be registered in Neon first.")
        return

    try:
        eligible_items = get_eligible_items(user_id)

    except (psycopg2.Error, RuntimeError) as error:
        print("Unable to load eligible products.")
        print("Database error:", error)
        return

    if not eligible_items:
        print("You have no eligible products to review.")
        return

    print("\n===== WRITE A PRODUCT REVIEW =====")

    for number, item in enumerate(eligible_items, start=1):
        print("-----------------------------")
        print(f"{number}. {item[2]}")
        print(f"Order ID: {item[1]}")
        print(f"Quantity: {item[3]}")

    while True:
        choice = input(
            "\nSelect a product to review (0 to cancel): "
        ).strip()

        if choice == "0":
            return

        try:
            selection = int(choice)
        except ValueError:
            print("Enter a valid number.")
            continue

        if 1 <= selection <= len(eligible_items):
            selected_item = eligible_items[selection - 1]
            break

        print("Invalid selection.")

    # Get rating
    while True:
        try:
            rating = int(input("Enter a rating (1-5): ").strip())

            if 1 <= rating <= 5:
                break

        except ValueError:
            pass

        print("Rating must be a number from 1 to 5.")

    # Get review text
    while True:
        review_text = input(
            "Write your review (max 1000 characters): "
        ).strip()

        if not review_text:
            print("Review cannot be empty.")
            continue

        if len(review_text) > 1000:
            print("Review must be 1000 characters or less.")
            continue

        break

    print("\n===== REVIEW SUMMARY =====")
    print(f"Product: {selected_item[2]}")
    print(f"Rating: {rating}/5")
    print(f"Review: {review_text}")

    confirm = input(
        "\nSubmit this review? (y/n): "
    ).strip().lower()

    if confirm != "y":
        print("Review cancelled.")
        return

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
                      AND lower(o.order_status) = 'completed'
                    ON CONFLICT (order_item_id) DO NOTHING
                    RETURNING review_id
                """, (
                    rating,
                    review_text,
                    selected_item[0],
                    user_id
                ))

                result = cur.fetchone()

    except (psycopg2.Error, RuntimeError) as error:
        print("\nUnable to save review.")
        print("Database error:", error)
        return

    if result is None:
        print(
            "\nReview was not submitted. "
            "This item may already have a review."
        )
        return

    print("\nYour review was submitted successfully!")


# =========================
# VIEW PRODUCT REVIEWS
# =========================

def view_product_reviews(account, store):
    """Display reviews for marketplace products."""

    user_id = account.get("user_id")

    if not user_id:
        print("Account must be registered in Neon first.")
        return

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT DISTINCT
                        l.listing_id::text,
                        l.title
                    FROM public.listings AS l
                    JOIN public.order_items AS oi
                        ON oi.listing_id = l.listing_id
                    JOIN public.reviews AS r
                        ON r.order_item_id = oi.order_item_id
                    ORDER BY l.title
                """)

                products = cur.fetchall()

    except (psycopg2.Error, RuntimeError) as error:
        print("\nUnable to load products.")
        print("Database error:", error)
        return

    if not products:
        print("There are no product reviews yet.")
        return

    print("\n===== PRODUCTS WITH REVIEWS =====")

    for number, product in enumerate(products, start=1):
        print(f"{number}. {product[1]}")

    while True:
        choice = input(
            "\nSelect a product (0 to return): "
        ).strip()

        if choice == "0":
            return

        try:
            selection = int(choice)
        except ValueError:
            print("Enter a valid number.")
            continue

        if 1 <= selection <= len(products):
            selected_product = products[selection - 1]
            break

        print("Invalid selection.")

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        r.rating,
                        r.review_text,
                        r.created_at,
                        p.username
                    FROM public.reviews AS r
                    JOIN public.order_items AS oi
                        ON oi.order_item_id = r.order_item_id
                    LEFT JOIN public.profiles AS p
                        ON p.user_id = r.buyer_id
                    WHERE oi.listing_id = %s::uuid
                    ORDER BY r.created_at DESC
                """, (selected_product[0],))

                reviews = cur.fetchall()

    except (psycopg2.Error, RuntimeError) as error:
        print("\nUnable to load reviews.")
        print("Database error:", error)
        return

    print(f"\n===== REVIEWS: {selected_product[1]} =====")

    for review in reviews:
        username = review[3] or "Marketplace Buyer"

        print("-----------------------------")
        print(f"Reviewer: {username}")
        print(f"Rating: {review[0]}/5")
        print(f"Review: {review[1]}")
        print(f"Date: {review[2]}")


# =========================
# REVIEWS MENU
# =========================

def reviews_menu(account, store):
    """Display review options based on account type."""

    while True:
        print("\n===== PRODUCT REVIEWS =====")

        if account.get("role") == "buyer":
            print("1. Write a Review")
            print("2. View Product Reviews")
            print("3. Return to Previous Menu")

            choice = input("Select an option (1-3): ").strip()

            if choice == "1":
                write_review(account, store)

            elif choice == "2":
                view_product_reviews(account, store)

            elif choice == "3":
                return

            else:
                print("Invalid selection.")

        else:
            print("1. View Product Reviews")
            print("2. Return to Previous Menu")

            choice = input("Select an option (1-2): ").strip()

            if choice == "1":
                view_product_reviews(account, store)

            elif choice == "2":
                return

            else:
                print("Invalid selection.")
