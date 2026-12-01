
"""Neon-backed marketplace support cases with reporter-only access."""

import psycopg2

from database import database_connection
from orders import refresh_orders


CASE_CATEGORIES = {
    "1": "Order Not Received",
    "2": "Damaged or Incorrect Product",
    "3": "Payment or Order Problem",
    "4": "Seller or Buyer Dispute",
    "5": "Other",
}


# =========================
# LOAD MY ORDERS
# =========================

def get_my_orders(account, store):
    """Load orders involving the signed-in account."""

    if not refresh_orders(account, store):
        return []

    return list(store.orders.values())


# =========================
# CREATE SUPPORT CASE
# =========================

def open_support_case(account, store):
    if account.get("role") not in ("buyer", "seller"):
        print("Support case creation denied.")
        return

    user_id = account.get("user_id")

    if not user_id:
        print("Account must be registered in Neon first.")
        return

    my_orders = get_my_orders(account, store)

    if not my_orders:
        print("You have no orders to report.")
        return

    print("\n===== OPEN SUPPORT CASE =====")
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
            order_number = int(value)
        except ValueError:
            print("Enter a valid Order ID.")
            continue

        order = store.orders.get(order_number)

        if order is None or order not in my_orders:
            print("Order not found or access denied.")
            continue

        break

    # Choose problem category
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

        if any(
            ord(ch) < 32 and ch not in "\n\t"
            or ord(ch) == 127
            for ch in description
        ):
            print("Description contains invalid control characters.")
            continue

        break

    case_description = (
        f"Category: {category}\n"
        f"Description: {description}"
    )

    # Confirm before submitting
    print("\n===== CASE SUMMARY =====")
    print(f"Order ID: {order_number}")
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

    # Check for an existing unresolved case
    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT case_id
                    FROM public.support_cases
                    WHERE reporting_user_id = %s::uuid
                      AND order_id = %s::uuid
                      AND lower(case_status) IN (
                          'open',
                          'in_progress',
                          'in progress'
                      )
                    LIMIT 1
                """, (
                    user_id,
                    order["database_id"]
                ))

                duplicate = cur.fetchone()

                if duplicate:
                    print(
                        "\nYou already have an unresolved "
                        "case for this order."
                    )
                    return

                # Verify order participation and insert the case
                cur.execute("""
                    INSERT INTO public.support_cases (
                        reporting_user_id,
                        order_id,
                        case_description
                    )
                    SELECT
                        %s::uuid,
                        o.order_id,
                        %s
                    FROM public.orders AS o
                    WHERE o.order_id = %s::uuid
                      AND (
                          (
                              %s = 'buyer'
                              AND o.buyer_id = %s::uuid
                          )
                          OR
                          (
                              %s = 'seller'
                              AND EXISTS (
                                  SELECT 1
                                  FROM public.order_items AS oi
                                  WHERE oi.order_id = o.order_id
                                    AND oi.seller_id = %s::uuid
                              )
                          )
                      )
                    RETURNING
                        case_id::text,
                        case_status,
                        created_at
                """, (
                    user_id,
                    case_description,
                    order["database_id"],
                    account["role"],
                    user_id,
                    account["role"],
                    user_id
                ))

                result = cur.fetchone()

    except (psycopg2.Error, RuntimeError) as error:
        print("\nUnable to save support case to Neon.")
        print("Database error:", error)
        return

    if result is None:
        print("\nOrder not found or access denied.")
        return

    case_id, status, created_at = result

    print("\nSupport case submitted successfully!")
    print(f"Case ID: {case_id}")
    print(f"Status: {status.title()}")
    print("Your case is awaiting support assignment.")


# =========================
# VIEW MY SUPPORT CASES
# =========================

def view_support_cases(account, store):
    if account.get("role") not in ("buyer", "seller"):
        print("Access denied.")
        return

    user_id = account.get("user_id")

    if not user_id:
        print("Account must be registered in Neon first.")
        return

    print("\n===== MY SUPPORT CASES =====")

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        case_id::text,
                        order_id::text,
                        case_description,
                        case_status,
                        assigned_staff_id,
                        created_at
                    FROM public.support_cases
                    WHERE reporting_user_id = %s::uuid
                    ORDER BY created_at DESC
                """, (user_id,))

                cases = cur.fetchall()

    except (psycopg2.Error, RuntimeError) as error:
        print("\nUnable to load support cases from Neon.")
        print("Database error:", error)
        return

    if not cases:
        print("You have no support cases.")
        return

    for case in cases:
        print("-----------------------------")
        print(f"Case ID: {case[0]}")
        print(f"Order ID: {case[1]}")
        print(f"Status: {case[3].title()}")

    while True:
        value = input(
            "\nEnter Case ID to view (0 to return): "
        ).strip()

        if value == "0":
            return

        case = next(
            (item for item in cases if item[0] == value),
            None
        )

        if case is None:
            print("Case not found.")
            continue

        print("\n===== SUPPORT CASE DETAILS =====")
        print(f"Case ID: {case[0]}")
        print(f"Order ID: {case[1]}")
        print(f"Status: {case[3].title()}")
        print(f"Created: {case[5]}")
        print(f"Description:\n{case[2]}")

        if case[4] is None:
            print("Assigned Staff: Awaiting assignment")
        else:
            print("Assigned Staff: Assigned")

        return


# =========================
# SUPPORT MENU
# =========================

def support_menu(account, store):
    if account.get("role") not in ("buyer", "seller"):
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
