
"""Reusable input validation for the marketplace CLI."""

from decimal import Decimal, InvalidOperation


# =========================
# PRODUCT CATEGORIES
# =========================

CATEGORIES = {
    "1": "Books",
    "2": "Home and Furniture",
    "3": "Gaming",
    "4": "Clothing",
    "5": "Electronics",
}


# =========================
# PRICE VALIDATION
# =========================

def ask_price(prompt):
    while True:
        try:
            value = input(prompt).strip()
            price = Decimal(value)

            if (
                not price.is_finite()
                or price < Decimal("0.01")
                or price > Decimal("999999.99")
                or price != price.quantize(Decimal("0.01"))
            ):
                print(
                    "Enter a price from $0.01 to $999999.99 "
                    "with at most 2 decimal places."
                )
                continue

            return price

        except InvalidOperation:
            print("Please enter a valid price.")


# =========================
# QUANTITY VALIDATION
# =========================

def ask_quantity(prompt, minimum=0):
    while True:
        try:
            value = input(prompt).strip()
            quantity = int(value)

            if minimum <= quantity <= 1_000_000:
                return quantity

            print(
                f"Enter a whole number between "
                f"{minimum} and 1000000."
            )

        except ValueError:
            print("Please enter a valid whole number.")


# =========================
# CATEGORY SELECTION
# =========================

def choose_category():
    while True:
        print("\nAvailable Categories:")

        for number, category in CATEGORIES.items():
            print(f"{number}. {category}")

        choice = input(
            "Select category: "
        ).strip()

        if choice in CATEGORIES:
            return CATEGORIES[choice]

        print("Invalid category. Please try again.")
