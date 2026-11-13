
"""Start the marketplace CLI with: python main.py"""

from accounts import login, register_account
from listings import browse_listings
from menus import buyer_menu, seller_menu
from storage import MarketplaceStore


def main():
    store = MarketplaceStore()

    while True:
        print("\n========== MARKETPLACE ==========")
        print("1. Log In")
        print("2. Register Account")
        print("3. Browse Listings")
        print("4. Exit")
        print("=================================")

        choice = input("Select an option (1-4): ").strip()

        if choice == "1":
            account = login(store)

            if account is not None:
                if account["role"] == "buyer":
                    buyer_menu(account, store)

                elif account["role"] == "seller":
                    seller_menu(account, store)

        elif choice == "2":
            register_account(store)

        elif choice == "3":
            browse_listings(store)

        elif choice == "4":
            print("\nThank you for visiting!")
            break

        else:
            print("\nInvalid selection. Please try again.")


if __name__ == "__main__":
    main()
