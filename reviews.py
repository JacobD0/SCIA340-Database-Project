
"""Reviews for individual products in completed orders."""

from datetime import datetime, timezone
from orders import refresh_orders
from listings import refresh_listings

# =========================
# CHECK REVIEW ELIGIBILITY
# =========================

def can_review(account, order, item, store):
    if account["role"] != "buyer":
        return False

    if order["buyer_email"] != account["email"]:
        return False

    if order["status"] != "Delivered":
        return False

    # Prevent duplicate reviews for this order item
    for review in store.reviews.values():
        if (
            review["order_id"] == order["id"]
            and review["listing_id"] == item["listing_id"]
        ):
            return False

    return True


# =========================
# WRITE PRODUCT REVIEW
# =========================

def write_review(account, store):
    if account["role"] != "buyer":
        print("Only buyers can write reviews.")
        return
    if not refresh_orders(account, store):
        return

    print("\n===== WRITE A REVIEW =====")

    eligible = []

    # Find delivered products this buyer can review
    for order in store.orders.values():
        for item in order["items"]:

            if can_review(account, order, item, store):
                eligible.append((order, item))

    if not eligible:
        print("No delivered products available for review.")
        return

    print("\nEligible Products:")

    for number, (order, item) in enumerate(eligible, 1):
        print(
            f"{number}. Order #{order['id']} - "
            f"{item['product_name']}"
        )

    # Select product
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

    order, item = eligible[selection - 1]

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

    # Enter review
    while True:
        text = input(
            "Write your review (max 500 characters): "
        ).strip()

        if (
            not text
            or len(text) > 500
            or any(
                ord(ch) < 32 or ord(ch) == 127
                for ch in text
            )
        ):
            print("Enter 1-500 printable characters.")
            continue

        break

    # Verify eligibility again before saving
    if not can_review(account, order, item, store):
        print("You cannot review this product.")
        return

    review_id = store.next_review_id
    store.next_review_id += 1

    store.reviews[review_id] = {
        "id": review_id,
        "order_id": order["id"],
        "listing_id": item["listing_id"],
        "buyer_email": account["email"],
        "product_name": item["product_name"],
        "rating": rating,
        "text": text,
        "timestamp": datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S UTC")
    }

    print("\nReview submitted successfully!")
    print(f"Product: {item['product_name']}")
    print(f"Rating: {rating}/5")


# =========================
# VIEW PRODUCT REVIEWS
# =========================

def view_product_reviews(store):

    if not refresh_listings(store):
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
            listing_id = int(value)
        except ValueError:
            print("Enter a valid Listing ID.")
            continue

        listing = store.listings.get(listing_id)

        if listing is not None:
            break

        print("Listing not found.")

    # Retrieve only reviews for the selected listing
    product_reviews = [
        review
        for review in store.reviews.values()
        if review["listing_id"] == listing["database_id"]
    
    ]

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
