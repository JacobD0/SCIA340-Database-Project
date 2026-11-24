
"""Public and private marketplace profile features."""


# =========================
# VIEW MY PROFILE
# =========================
from listings import refresh_listings

def view_my_profile(account, store):
    if account["role"] not in ("buyer", "seller"):
        print("Access denied.")
        return

    profile = store.profiles.get(account["email"])

    if profile is None:
        print("Profile not found.")
        return

    print("\n===== MY PROFILE =====")

    print("\n--- PRIVATE INFORMATION ---")
    print(f"Name: {account['name']}")
    print(f"Login Email: {account['email']}")
    print(f"Account Type: {account['role'].capitalize()}")

    print("\n--- PUBLIC INFORMATION ---")
    print(f"Profile ID: {profile['id']}")
    print(f"Username: {profile['display_name']}")
    print(f"Bio: {profile['bio'] or 'Not set'}")

    print("\nYour private information is not shown "
          "to other marketplace users.")


# =========================
# EDIT PUBLIC PROFILE
# =========================

def edit_my_profile(account, store):
    if account["role"] not in ("buyer", "seller"):
        print("Access denied.")
        return

    profile = store.profiles.get(account["email"])

    if profile is None:
        print("Profile not found.")
        return

    while True:
        print("\n===== EDIT PUBLIC PROFILE =====")
        print("1. Change Username")
        print("2. Change Biography")
        print("3. Return to Profile Menu")

        choice = input("Select an option: ").strip()

        if choice == "1":
            while True:
                name = input(
                    "New public display name (2-40 characters): "
                ).strip()

                if (
                    2 <= len(name) <= 40
                    and all(
                        ord(ch) >= 32 and ord(ch) != 127
                        for ch in name
                    )
                ):
                    profile["display_name"] = name
                    print("Display name updated!")
                    break

                print("Enter 2-40 printable characters.")

        elif choice == "2":
            while True:
                bio = input(
                    "New public bio (max 250 characters, "
                    "blank to clear): "
                ).strip()

                if (
                    len(bio) <= 250
                    and all(
                        ord(ch) >= 32 and ord(ch) != 127
                        for ch in bio
                    )
                ):
                    profile["bio"] = bio
                    print("Biography updated!")
                    break

                print("Enter at most 250 printable characters.")

        elif choice == "3":
            return

        else:
            print("Invalid selection.")


# =========================
# VIEW PUBLIC SELLER PROFILE
# =========================

def view_seller_profile(store):
    if not refresh_listings(store):
        return
    print("\n===== PUBLIC SELLER PROFILES =====")

    if not store.listings:
        print("No seller listings available.")
        return

    print("\nAvailable Products:")

    for listing in store.listings.values():
        print(
            f"Listing #{listing['id']} - {listing['name']}"
        )

    while True:
        value = input(
            "\nEnter Listing ID (0 to return): "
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

        # Internal lookup only: do not reveal seller email
        seller_email = listing["seller_email"]
        profile = store.profiles.get(seller_email)

        if profile is None:
            print("Public profile unavailable.")
            return

        print("\n===== SELLER PUBLIC PROFILE =====")
        print(f"Profile ID: {profile['id']}")
        print(f"Seller: {profile['display_name']}")
        print(f"Bio: {profile['bio'] or 'No biography'}")
        print(f"Product: {listing['name']}")
        print("================================")

        return


# =========================
# PROFILE MENU
# =========================

def profiles_menu(account, store):
    if account["role"] not in ("buyer", "seller"):
        print("Profile access denied.")
        return

    while True:
        print("\n===== PROFILE MENU =====")
        print("1. View My Profile")
        print("2. Edit My Public Profile")
        print("3. View Seller Public Profile")
        print("4. Return to Previous Menu")

        choice = input("Select an option (1-4): ").strip()

        if choice == "1":
            view_my_profile(account, store)

        elif choice == "2":
            edit_my_profile(account, store)

        elif choice == "3":
            view_seller_profile(store)

        elif choice == "4":
            return

        else:
            print("Invalid selection.")
