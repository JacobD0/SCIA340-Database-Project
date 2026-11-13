
"""Verified purchase reviews for completed marketplace orders."""

from datetime import datetime, timezone


# =========================
# REVIEW ELIGIBILITY
# =========================

def can_review(account, order, store):
    # Only buyers can submit reviews
    if account["role"] != "buyer":
        return False

    # Buyer must own the order
    if order["buyer_email"] != account["email"]:
        return False

    # Order must be delivered
    if order["status"] != "Delivered":
        return False

    # Prevent duplicate reviews for the same order
    for review in store.reviews.values():
        if review["order_id"] == order["id"]:
            return False

    return True


# =========================
# WRITE A REVIEW
# =========================

def write_review(account, store):
    if account["role"] != "buyer":
        print("Only buyers can write reviews.")
        return

    print("\n===== WRITE A REVIEW =====")
    print("Eligible completed orders:")

    eligible = []

    for order in store.orders.values():
        if can_review(account, order, store):
            eligible.append(order)

            print("--------------------------------")
            print(f"Order ID: {order['id']}")
            print(f"Product: {order['product_name']}")
            print(f"Status: {order['status']}")

    if not eligible:
        print("\nNo eligible orders available.")
        print("You must receive a product before reviewing it.")
        return

    # Select the completed order
    while True:
        value = input(
            "\nEnter Order ID (0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            order_id = int(value)
        except ValueError:
            print("Enter a valid order ID.")
            continue

        order = store.orders.get(order_id)

        if order is None or not can_review(account, order, store):
            print("Order not found or not eligible for review.")
            continue

        break

    # Select a rating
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

    # Write review text
    while True:
        text = input(
            "Write your review (max 500 characters): "
        ).strip()

        if not text:
            print("Review cannot be empty.")
            continue

        if len(text) > 500:
            print("Review must be 500 characters or less.")
            continue

        if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
            print("Review cannot contain control characters.")
            continue

        break

    # Recheck eligibility before saving
    if not can_review(account, order, store):
        print("Order is no longer eligible for review.")
        return

    review_id = store.next_review_id
    store.next_review_id += 1

    # Save review temporarily
    store.reviews[review_id] = {
        "id": review_id,
        "order_id": order["id"],
        "listing_id": order["listing_id"],
        "buyer_email": account["email"],
        "product_name": order["product_name"],
        "rating": rating,
        "text": text,
        "timestamp": datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S UTC")
    }

    print("\nReview submitted successfully!")
    print(f"Review ID: {review_id}")
    print(f"Product: {order['product_name']}")
    print(f"Rating: {rating}/5")


# =========================
# VIEW PRODUCT REVIEWS
# =========================

def view_product_reviews(store):
    print("\n===== VIEW PRODUCT REVIEWS =====")

    if not store.listings:
        print("No products available.")
        return

    for listing in store.listings.values():
        print(
            f"ID: {listing['id']} | "
            f"{listing['name']}"
        )

    while True:
        value = input(
            "\nEnter Listing ID (0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            listing_id = int(value)
        except ValueError:
            print("Enter a valid listing ID.")
            continue

        listing = store.listings.get(listing_id)

        if listing is None:
            print("Listing not found.")
            continue

        break

    product_reviews = []

    for review in store.reviews.values():
        if review["listing_id"] == listing_id:
            product_reviews.append(review)

    print(f"\n===== REVIEWS FOR {listing['name']} =====")

    if not product_reviews:
        print("No reviews for this product yet.")
        return

    total_rating = sum(
        review["rating"] for review in product_reviews
    )

    average = total_rating / len(product_reviews)

    print(f"Average Rating: {average:.1f}/5")
    print(f"Total Reviews: {len(product_reviews)}")

    for review in product_reviews:
        print("--------------------------------")
        print(f"Rating: {review['rating']}/5")
        print("Verified purchase")
        print(f"Date: {review['timestamp']}")
        print(f"Review: {review['text']}")

    print("--------------------------------")


# =========================
# BUYER REVIEW MENU
# =========================

def reviews_menu(account, store):
    if account["role"] != "buyer":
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
            view_product_reviews(store)

        elif choice == "3":
            return

        else:
            print("Invalid selection.")
