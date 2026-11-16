
"""Start the marketplace CLI with: python main.py"""

from accounts import login, register_account
from listings import browse_listings
from menus import buyer_menu, seller_menu
from storage import MarketplaceStore
from admin import setup_demo_admin, admin_menu
from staff import support_staff_menu
from audit import audit_menu
from profiles import view_seller_profile
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(
    os.getenv("DATABASE_URL")
)

print("Connected to Neon!")


def main():
    store = MarketplaceStore()

    setup_demo_admin(store)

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

            if account is not None:
                role = account["role"]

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

        elif choice == "2":
            register_account(store)

        elif choice == "3":
            browse_listings(store)

        elif choice == "4":
            view_seller_profile(store)

        elif choice == "5":
            print("\nThank you for visiting!")
            break

        else:
            print("\nInvalid selection. Please try again.")


if __name__ == "__main__":
    main()
