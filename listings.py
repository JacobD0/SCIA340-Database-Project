
"""Marketplace product creation, browsing and seller-owned editing."""

from helpers import ask_price, ask_quantity, choose_category


def create_listing(account, store):
    if account["role"] != "seller":
        print("Only sellers can create listings.")
        return

    print("\n===== CREATE PRODUCT LISTING =====")

    while True:
        name = input("Product name: ").strip()

        if 1 <= len(name) <= 100:
            break

        print("Name must be between 1 and 100 characters.")

    while True:
        description = input("Description: ").strip()

        if 1 <= len(description) <= 500:
            break

        print("Description must be between 1 and 500 characters.")

    category = choose_category()
    price = ask_price("Product price ($): ")
    quantity = ask_quantity("Available quantity: ", minimum=1)

    listing_id = store.next_listing_id
    store.next_listing_id += 1

    store.listings[listing_id] = {
        "id": listing_id,
        "seller_email": account["email"],
        "name": name,
        "description": description,
        "category": category,
        "price": price,
        "quantity": quantity,
    }

    print("\nProduct listing created successfully!")
    print(f"Listing ID: {listing_id}")
    print(f"Product: {name}")
    print(f"Price: ${price:.2f}")
    print(f"Quantity: {quantity}")


def browse_listings(store, seller_email=None):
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


def edit_listing(account, store):
    if account["role"] != "seller":
        print("Only sellers can edit listings.")
        return

    print("\n===== EDIT PRODUCT LISTING =====")

    browse_listings(store, account["email"])

    while True:
        value = input(
            "Enter Listing ID to edit (or 0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            listing_id = int(value)

        except ValueError:
            print("Please enter a valid listing ID.")
            continue

        listing = store.listings.get(listing_id)

        if (
            listing is None
            or listing["seller_email"] != account["email"]
        ):
            print("Listing not found or you do not own this listing.")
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

        if choice == "1":
            while True:
                name = input("New product name: ").strip()

                if 1 <= len(name) <= 100:
                    listing["name"] = name
                    print("Product name updated!")
                    break

                print("Name must be between 1 and 100 characters.")

        elif choice == "2":
            while True:
                description = input("New description: ").strip()

                if 1 <= len(description) <= 500:
                    listing["description"] = description
                    print("Description updated!")
                    break

                print("Description must be between 1 and 500 characters.")

        elif choice == "3":
            listing["category"] = choose_category()
            print("Category updated!")

        elif choice == "4":
            listing["price"] = ask_price("New price ($): ")
            print("Price updated!")

        elif choice == "5":
            listing["quantity"] = ask_quantity(
                "New available quantity: "
            )
            print("Quantity updated!")

        elif choice == "6":
            print("\nFinished editing listing!")
            return

        else:
            print("Invalid selection.")
