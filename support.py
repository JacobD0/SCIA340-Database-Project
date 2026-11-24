
"""Marketplace support cases with reporter-only access."""

from datetime import datetime, timezone
from orders import refresh_orders

CASE_CATEGORIES = {
    "1": "Order Not Received",
    "2": "Damaged or Incorrect Product",
    "3": "Payment or Order Problem",
    "4": "Seller or Buyer Dispute",
    "5": "Other",
}


def can_access_case(account, case):
    """Reporter access. Staff access will be added later."""
    return (
        account["role"] in ("buyer", "seller")
        and case["reporter_email"] == account["email"]
    )


def get_my_orders(account, store):
    """Find orders involving the signed-in account."""
   
    if not refresh_orders(account, store):
        return []
  
    my_orders = []

    for order in store.orders.values():
        if account["role"] == "buyer":
            if order["buyer_email"] == account["email"]:
                my_orders.append(order)

        elif account["role"] == "seller":
            if order["seller_email"] == account["email"]:
                my_orders.append(order)

    return my_orders


# =========================
# CREATE SUPPORT CASE
# =========================

def open_support_case(account, store):
    if account["role"] not in ("buyer", "seller"):
        print("Support case creation denied.")
        return

    print("\n===== OPEN SUPPORT CASE =====")

    my_orders = get_my_orders(account, store)

    if not my_orders:
        print("You have no orders to report.")
        return

    print("\nYour Orders:")

    for order in my_orders:
        print("-----------------------------")
        print(f"Order ID: {order['id']}")
        print(f"Product: {order['product_name']}")
        print(f"Status: {order['status']}")

    while True:
        value = input(
            "\nEnter Order ID (0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            order_id = int(value)
        except ValueError:
            print("Enter a valid Order ID.")
            continue

        order = store.orders.get(order_id)

        # Verify the account is involved in this order
        if order is None or not any(
            item["id"] == order_id for item in my_orders
        ):
            print("Order not found or access denied.")
            continue

        # Prevent duplicate unresolved cases for this reporter/order
        duplicate = any(
            case["order_id"] == order_id
            and case["reporter_email"] == account["email"]
            and case["status"] in ("Open", "In Progress")
            for case in store.support_cases.values()
        )

        if duplicate:
            print("You already have an unresolved case for this order.")
            continue

        break

    # Choose a problem category
    while True:
        print("\n===== ISSUE CATEGORY =====")

        for number, category in CASE_CATEGORIES.items():
            print(f"{number}. {category}")

        choice = input("Select category: ").strip()

        if choice in CASE_CATEGORIES:
            category = CASE_CATEGORIES[choice]
            break

        print("Invalid category.")

    # Get problem description
    while True:
        description = input(
            "\nDescribe the problem (max 1000 characters): "
        ).strip()

        if not description:
            print("Description cannot be empty.")
            continue

        if len(description) > 1000:
            print("Description must be 1000 characters or less.")
            continue

        if any(ord(ch) < 32 or ord(ch) == 127 for ch in description):
            print("Description contains invalid control characters.")
            continue

        break

    # Confirm before submitting
    print("\n===== CASE SUMMARY =====")
    print(f"Order ID: {order_id}")
    print(f"Category: {category}")
    print(f"Description: {description}")

    while True:
        confirm = input(
            "Submit this support case? (y/n): "
        ).strip().lower()

        if confirm == "n":
            print("Case cancelled.")
            return

        if confirm == "y":
            break

        print("Please enter y or n.")

    case_id = store.next_case_id
    store.next_case_id += 1

    store.support_cases[case_id] = {
        "id": case_id,
        "order_id": order_id,
        "reporter_email": account["email"],
        "category": category,
        "description": description,
        "status": "Open",
        "assigned_staff_email": None,
        "resolution": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    print("\nSupport case submitted successfully!")
    print(f"Case ID: {case_id}")
    print("Status: Open")
    print("Your case is awaiting support assignment.")


# =========================
# VIEW MY SUPPORT CASES
# =========================

def view_support_cases(account, store):
    if account["role"] not in ("buyer", "seller"):
        print("Access denied.")
        return

    print("\n===== MY SUPPORT CASES =====")

    my_cases = [
        case
        for case in store.support_cases.values()
        if can_access_case(account, case)
    ]

    if not my_cases:
        print("You have no support cases.")
        return

    for case in my_cases:
        print("-----------------------------")
        print(f"Case ID: {case['id']}")
        print(f"Order ID: {case['order_id']}")
        print(f"Category: {case['category']}")
        print(f"Status: {case['status']}")

    while True:
        value = input(
            "\nEnter Case ID to view (0 to return): "
        ).strip()

        if value == "0":
            return

        try:
            case_id = int(value)
        except ValueError:
            print("Enter a valid Case ID.")
            continue

        case = store.support_cases.get(case_id)

        # Check authorization before displaying private details
        if case is None or not can_access_case(account, case):
            print("Case not found.")
            continue

        print("\n===== SUPPORT CASE DETAILS =====")
        print(f"Case ID: {case['id']}")
        print(f"Order ID: {case['order_id']}")
        print(f"Category: {case['category']}")
        print(f"Status: {case['status']}")
        print(f"Created: {case['created_at']}")
        print(f"Description: {case['description']}")

        if case["assigned_staff_email"] is None:
            print("Assigned Staff: Awaiting assignment")
        else:
            print("Assigned Staff: Assigned")

        if case["resolution"] is not None:
            print(f"Resolution: {case['resolution']}")

        return


# =========================
# SUPPORT MENU
# =========================

def support_menu(account, store):
    if account["role"] not in ("buyer", "seller"):
        print("Access denied.")
        return

    while True:
        print("\n===== SUPPORT CENTER =====")
        print("1. Open Support Case")
        print("2. View My Support Cases")
        print("3. Return to Previous Menu")

        choice = input("Select an option (1-3): ").strip()

        if choice == "1":
            open_support_case(account, store)

        elif choice == "2":
            view_support_cases(account, store)

        elif choice == "3":
            return

        else:
            print("Invalid selection.")
