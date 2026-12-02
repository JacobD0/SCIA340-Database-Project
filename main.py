"""Start the Neon-backed marketplace CLI with: python main.py"""

import psycopg2

from accounts import login, register_account, logout_internal
from admin import admin_menu
from audit import audit_menu
from database import test_connection
from listings import browse_listings
from menus import buyer_menu, seller_menu
from profiles import view_seller_profile
from staff import support_staff_menu
from storage import MarketplaceStore


def main():
    try:
        if not test_connection():
            print("Neon connection check failed.")
            return

        print("\nConnected to Neon successfully!")

    except (psycopg2.Error, RuntimeError):
        print("\nCould not connect to Neon.")
        print(
            "Check your local .env and database permissions."
        )
        return

    store = MarketplaceStore()

    guest = {
        "role": "guest",
        "user_id": None
    }

    while True:
        print("\n========== MARKETPLACE ==========")
        print("1. Log In")
        print("2. Register Account")
        print("3. Browse Listings")
        print("4. View Seller Public Profile")
        print("5. Exit")
        print("=================================")

        choice = input("Select an option (1-5): ").strip()

        if choice == "1":
            account = login(store)

            if account is None:
                continue

            role = account.get("role")

            try:
                if role == "buyer":
                    buyer_menu(account, store)

                elif role == "seller":
                    seller_menu(account, store)

                elif role == "support":
                    support_staff_menu(account, store)

                elif role == "admin":
                    admin_menu(account, store)

                elif role == "auditor":
                    audit_menu(account, store)
                    print("\nAuditor logged out.")

                else:
                    print("Unknown account role.")

            finally:
                logout_internal(account)

        elif choice == "2":
            register_account(store)

        elif choice == "3":
            browse_listings(guest, store)

        elif choice == "4":
            view_seller_profile(store, account=guest)

        elif choice == "5":
            print("\nThank you for visiting!")
            break

        else:
            print(
                "\nInvalid selection. Please try again."
            )


if __name__ == "__main__":
    main()