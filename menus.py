


from listings import browse_listings, create_listing, edit_listing
from orders import place_order, view_orders, fulfill_order
from messages import messages_menu
from reviews import reviews_menu, view_product_reviews
from support import support_menu
from profiles import profiles_menu


# =========================
# BUYER MENU
# =========================

def buyer_menu(account, store):
    while True:
        print("\n========== BUYER MENU ==========")
        print(f"Logged in as: {account['name']}")
        print("1. Browse Listings")
        print("2. Place an Order")
        print("3. View My Orders")
        print("4. Messages")
        print("5. Product Reviews")
        print("6. Support Cases")
        print("7. My Profile")
        print("8. Log Out")
        print("================================")

        choice = input("Select an option (1-8): ").strip()

        if choice == "1":
            browse_listings(store)

        elif choice == "2":
            place_order(account, store)

        elif choice == "3":
            view_orders(account, store)

        elif choice == "4":
            messages_menu(account, store)

        elif choice == "5":
            reviews_menu(account, store)

        elif choice == "6":
            support_menu(account, store)

        elif choice == "7":
            profiles_menu(account, store)

        elif choice == "8":
            print("\nYou have logged out.")
            return

        else:
            print("\nInvalid selection.")


# =========================
# SELLER MENU
# =========================

def seller_menu(account, store):
    while True:
        print("\n========== SELLER MENU ==========")
        print(f"Logged in as: {account['name']}")
        print("1. View My Listings")
        print("2. Create a Listing")
        print("3. Edit a Listing")
        print("4. View Customer Orders")
        print("5. Fulfill an Order")
        print("6. Messages")
        print("7. View Product Reviews")
        print("8. Support Cases")
        print("9. My Profile")
        print("10. Log Out")
        print("=================================")

        choice = input("Select an option (1-10): ").strip()

        if choice == "1":
            browse_listings(store, account["email"])

        elif choice == "2":
            create_listing(account, store)

        elif choice == "3":
            edit_listing(account, store)

        elif choice == "4":
            view_orders(account, store)

        elif choice == "5":
            fulfill_order(account, store)

        elif choice == "6":
            messages_menu(account, store)

        elif choice == "7":
            view_product_reviews(store)

        elif choice == "8":
            support_menu(account, store)

        elif choice == "9":
            profiles_menu(account, store)

        elif choice == "10":
            print("\nYou have logged out.")
            return

        else:
            print("\nInvalid selection.")
