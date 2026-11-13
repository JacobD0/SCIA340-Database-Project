
import hashlib
import hmac
import os
from decimal import Decimal, InvalidOperation
from getpass import getpass


# Approved marketplace categories
CATEGORIES = {
    "1": "Electronics",
    "2": "Clothing",
    "3": "Books",
    "4": "Home & Garden",
    "5": "Sports"
}


# =========================
# ACCOUNT REGISTRATION
# =========================

def register_account(accounts):
    print("\n===== REGISTER ACCOUNT =====")

    while True:
        name = input("Enter your name: ").strip()
        if name:
            break
        print("Name cannot be empty.")

    while True:
        email = input("Enter your email: ").strip().lower()

        parts = email.split("@")

        if (
            len(parts) != 2
            or not parts[0]
            or "." not in parts[1]
            or " " in email
        ):
            print("Invalid email. Please try again.")

        elif email in accounts:
            print("This email is already registered.")

        else:
            break

    while True:
        print("\nSelect account type:")
        print("1. Buyer")
        print("2. Seller")

        choice = input("Select an option: ").strip()

        if choice == "1":
            role = "buyer"
            break
        elif choice == "2":
            role = "seller"
            break
        else:
            print("Invalid selection.")

    while True:
        password = getpass("Create a password: ")

        if len(password) < 12:
            print("Password must be at least 12 characters.")
            continue

        confirm = getpass("Confirm password: ")

        if password != confirm:
            print("Passwords do not match. Try again.")
            continue

        break

    salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    accounts[email] = {
        "name": name,
        "email": email,
        "role": role,
        "salt": salt,
        "password_hash": password_hash
    }

    print("\nAccount created successfully!")
    print(f"Welcome, {name}!")
    print(f"Account type: {role.capitalize()}")


# =========================
# LOGIN SYSTEM
# =========================

def login(accounts, listings):
    print("\n===== LOG IN =====")

    while True:
        email = input(
            "Enter email (or 0 to return): "
        ).strip().lower()

        if email == "0":
            return

        password = getpass("Enter password: ")
        account = accounts.get(email)

        if account is not None:
            entered_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                account["salt"],
                600000
            )

            if hmac.compare_digest(
                entered_hash,
                account["password_hash"]
            ):
                print("\nLogin successful!")
                print(f"Welcome back, {account['name']}!")

                if account["role"] == "buyer":
                    buyer_menu(account, listings)

                elif account["role"] == "seller":
                    seller_menu(account, listings)

                return

        print("\nIncorrect email or password.")
        print("Please try again.")


# =========================
# CREATE PRODUCT LISTING
# =========================

def create_listing(account, listings):
    if account["role"] != "seller":
        print("Only sellers can create listings.")
        return

    print("\n===== CREATE PRODUCT LISTING =====")

    # Product name
    while True:
        name = input("Product name: ").strip()

        if 1 <= len(name) <= 100:
            break

        print("Name must be between 1 and 100 characters.")

    # Product description
    while True:
        description = input("Description: ").strip()

        if 1 <= len(description) <= 500:
            break

        print("Description must be between 1 and 500 characters.")

    # Select an approved category
    while True:
        print("\nAvailable Categories:")

        for number, category in CATEGORIES.items():
            print(f"{number}. {category}")

        choice = input("Select category: ").strip()

        if choice in CATEGORIES:
            category = CATEGORIES[choice]
            break

        print("Invalid category. Please try again.")

    # Product price
    while True:
        try:
            price = Decimal(
                input("Product price ($): ").strip()
            )

            if (
                not price.is_finite()
                or price < Decimal("0.01")
                or price > Decimal("999999.99")
                or price != price.quantize(Decimal("0.01"))
            ):
                print("Enter a valid price with at most 2 decimal places.")
                continue

            break

        except InvalidOperation:
            print("Invalid price. Please enter a number.")

    # Available quantity
    while True:
        try:
            quantity = int(
                input("Available quantity: ").strip()
            )

            if 1 <= quantity <= 1000000:
                break

            print("Quantity must be between 1 and 1000000.")

        except ValueError:
            print("Please enter a whole number.")

    # Assign a unique listing ID
    listing_id = max(listings.keys(), default=0) + 1

    # Save the listing temporarily
    listings[listing_id] = {
        "id": listing_id,
        "seller_email": account["email"],
        "name": name,
        "description": description,
        "category": category,
        "price": price,
        "quantity": quantity
    }

    print("\nProduct listing created successfully!")
    print(f"Listing ID: {listing_id}")
    print(f"Product: {name}")
    print(f"Price: ${price:.2f}")
    print(f"Quantity: {quantity}")


# =========================
# VIEW PRODUCT LISTINGS
# =========================

def browse_listings(listings, seller_email=None):
    print("\n========== PRODUCT LISTINGS ==========")

    found = False

    for listing in listings.values():

        # Filter by seller when viewing own listings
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
        print("--------------------------------------")

    if not found:
        print("No products available.")

    print("======================================")





# =========================
# EDIT PRODUCT LISTING
# =========================

def edit_listing(account, listings):
    if account["role"] != "seller":
        print("Only sellers can edit listings.")
        return

    print("\n===== EDIT PRODUCT LISTING =====")

    # Show the seller's existing products
    browse_listings(listings, account["email"])

    while True:
        listing_input = input(
            "Enter Listing ID to edit (or 0 to cancel): "
        ).strip()

        if listing_input == "0":
            return

        try:
            listing_id = int(listing_input)
        except ValueError:
            print("Please enter a valid listing ID.")
            continue

        listing = listings.get(listing_id)

        # Verify listing exists and belongs to seller
        if listing is None or listing["seller_email"] != account["email"]:
            print("Listing not found or you do not own this listing.")
            continue

        break

    # Editing menu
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
            while True:
                print("\nAvailable Categories:")

                for number, category in CATEGORIES.items():
                    print(f"{number}. {category}")

                category_choice = input("Select category: ").strip()

                if category_choice in CATEGORIES:
                    listing["category"] = CATEGORIES[category_choice]
                    print("Category updated!")
                    break

                print("Invalid category.")

        elif choice == "4":
            while True:
                try:
                    price = Decimal(
                        input("New price ($): ").strip()
                    )

                    if (
                        not price.is_finite()
                        or price < Decimal("0.01")
                        or price > Decimal("999999.99")
                        or price != price.quantize(Decimal("0.01"))
                    ):
                        print("Enter a valid price with at most 2 decimal places.")
                        continue

                    listing["price"] = price
                    print("Price updated!")
                    break

                except InvalidOperation:
                    print("Please enter a valid number.")

        elif choice == "5":
            while True:
                try:
                    quantity = int(
                        input("New available quantity: ").strip()
                    )

                    if 0 <= quantity <= 1000000:
                        listing["quantity"] = quantity
                        print("Quantity updated!")
                        break

                    print("Quantity must be between 0 and 1000000.")

                except ValueError:
                    print("Please enter a whole number.")

        elif choice == "6":
            print("\nFinished editing listing!")
            return

        else:
            print("Invalid selection. Please try again.")



# =========================
# BUYER MENU
# =========================

def buyer_menu(account, listings):
    while True:
        print("\n========== BUYER MENU ==========")
        print(f"Logged in as: {account['name']}")
        print("1. Browse Listings")
        print("2. Place an Order")
        print("3. View My Orders")
        print("4. Send a Message")
        print("5. Write a Review")
        print("6. Open Support Case")
        print("7. Log Out")
        print("================================")

        choice = input("Select an option (1-7): ").strip()

        if choice == "1":
            browse_listings(listings)

        elif choice == "2":
            print("\nOrder system coming soon!")

        elif choice == "3":
            print("\nYour orders coming soon!")

        elif choice == "4":
            print("\nMessaging system coming soon!")

        elif choice == "5":
            print("\nReview system coming soon!")

        elif choice == "6":
            print("\nSupport cases coming soon!")

        elif choice == "7":
            print("\nYou have logged out.")
            break

        else:
            print("\nInvalid selection.")


# =========================
# SELLER MENU
# =========================

def seller_menu(account, listings):
    while True:
        print("\n========== SELLER MENU ==========")
        print(f"Logged in as: {account['name']}")
        print("1. View My Listings")
        print("2. Create a Listing")
        print("3. Edit a Listing")
        print("4. View Customer Orders")
        print("5. Fulfill an Order")
        print("6. View Messages")
        print("7. Log Out")
        print("=================================")

        choice = input("Select an option (1-7): ").strip()

        if choice == "1":
            browse_listings(listings, account["email"])

        elif choice == "2":
            create_listing(account, listings)

        elif choice == "3":
            edit_listing(account, listings)

        elif choice == "4":
            print("\nCustomer orders coming soon!")

        elif choice == "5":
            print("\nOrder fulfillment coming soon!")

        elif choice == "6":
            print("\nMessages coming soon!")

        elif choice == "7":
            print("\nYou have logged out.")
            break

        else:
            print("\nInvalid selection.")


# =========================
# MAIN MENU
# =========================

def main():
    accounts = {}
    listings = {}

    while True:
        print("\n========== MARKETPLACE ==========")
        print("1. Log In")
        print("2. Register Account")
        print("3. Browse Listings")
        print("4. Exit")
        print("=================================")

        choice = input("Select an option (1-4): ").strip()

        if choice == "1":
            login(accounts, listings)

        elif choice == "2":
            register_account(accounts)

        elif choice == "3":
            browse_listings(listings)

        elif choice == "4":
            print("\nThank you for visiting!")
            break

        else:
            print("\nInvalid selection. Please try again.")


if __name__ == "__main__":
    main()
