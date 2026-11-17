
"""Reusable input validation for the terminal interface."""

from decimal import Decimal, InvalidOperation


CATEGORIES = {
    "1": "Books",
    "2": "Home and Furniture",
    "3": "Gaming",
    "4": "Clothing",
    "5": "Electronics",
}


def ask_price(prompt):
    while True:
        try:
            price = Decimal(input(prompt).strip())

            if (
                not price.is_finite()
                or price < Decimal("0.01")
                or price > Decimal("999999.99")
                or price != price.quantize(Decimal("0.01"))
            ):
                print("Enter a price from $0.01 to $999999.99, with at most 2 decimal places.")
                continue

            return price

        except InvalidOperation:
            print("Please enter a valid price.")


def ask_quantity(prompt, minimum=0):
    while True:
        try:
            quantity = int(input(prompt).strip())

            if minimum <= quantity <= 1_000_000:
                return quantity

            print(f"Enter a whole number between {minimum} and 1000000.")

        except ValueError:
            print("Please enter a whole number.")


def choose_category():
    while True:
        print("\nAvailable Categories:")

        for number, category in CATEGORIES.items():
            print(f"{number}. {category}")

        choice = input("Select category: ").strip()

        if choice in CATEGORIES:
            return CATEGORIES[choice]

        print("Invalid category. Please try again.")
