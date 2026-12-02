"""Persistent marketplace support cases backed by Neon."""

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


def _pretty_status(status):
    return str(
        status or "Unknown"
    ).replace("_", " ").title()


def get_my_orders(account, store):
    if not refresh_orders(account, store):
        return []

    return list(store.orders.values())


def _load_my_cases(account):
    user_id = account.get("user_id")

    if not user_id:
        raise RuntimeError("Neon account required.")

    with database_connection(user_id=user_id) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    case_id::text,
                    order_id::text,
                    case_description,
                    case_status,
                    assigned_staff_id::text,
                    resolution_text,
                    created_at
                FROM public.support_cases
                WHERE reporting_user_id = %s::uuid
                ORDER BY created_at DESC
                """,
                (user_id,)
            )

            return cur.fetchall()


def open_support_case(account, store):
    if account.get("role") not in ("buyer", "seller"):
        print("Support case creation denied.")
        return

    user_id = account.get("user_id")

    if not user_id:
        print("Please sign in using a Neon account.")
        return

    orders = get_my_orders(account, store)

    if not orders:
        print("You have no accessible orders to report.")
        return

    print("\n===== OPEN SUPPORT CASE =====")

    for order in orders:
        print(
            f"Order #{order['id']}: "
            f"{order['product_name']} "
            f"({order['status']})"
        )

    by_number = {
        str(o["id"]): o
        for o in orders
    }

    while True:
        choice = input(
            "Order number (0 to cancel): "
        ).strip()

        if choice == "0":
            return

        order = by_number.get(choice)

        if order:
            break

        print("Choose one of your listed orders.")

    print("\n===== ISSUE CATEGORY =====")

    for number, label in CASE_CATEGORIES.items():
        print(f"{number}. {label}")

    while True:
        category = CASE_CATEGORIES.get(
            input("Category: ").strip()
        )

        if category:
            break

        print("Invalid category.")

    while True:
        description = input(
            "Describe the problem (max 1000 characters): "
        ).strip()

        valid = (
            1 <= len(description) <= 1000
            and all(
                ord(c) >= 32 and ord(c) != 127
                for c in description
            )
        )

        if valid:
            break

        print("Use 1-1000 printable characters.")

    confirm = input(
        "Submit this support case? (y/n): "
    ).strip().lower()

    if confirm != "y":
        print("Case cancelled.")
        return

    body = f"Category: {category}\n\n{description}"

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO public.support_cases (
                        reporting_user_id,
                        order_id,
                        case_description,
                        case_status
                    )
                    VALUES (
                        %s::uuid,
                        %s::uuid,
                        %s,
                        'open'
                    )
                    RETURNING case_id::text
                    """,
                    (
                        user_id,
                        order["database_id"],
                        body
                    )
                )

                case_id = cur.fetchone()[0]

    except (psycopg2.Error, RuntimeError):
        print(
            "Neon denied or could not save the case. "
            "Check support-case grants and RLS."
        )
        return

    print("\nSupport case saved in Neon!")
    print(f"Case ID: {case_id}")
    print("Status: Open")


def view_support_cases(account, store):
    if account.get("role") not in ("buyer", "seller"):
        print("Access denied.")
        return

    try:
        cases = _load_my_cases(account)

    except (psycopg2.Error, RuntimeError):
        print("Unable to load your cases from Neon.")
        return

    if not cases:
        print("You have no support cases.")
        return

    print("\n===== MY SUPPORT CASES =====")

    for number, case in enumerate(cases, 1):
        print(
            f"{number}. {_pretty_status(case[3])} "
            f"| Order {case[1]} "
            f"| {case[0]}"
        )

    while True:
        choice = input(
            "Choose case number (0 to return): "
        ).strip()

        if choice == "0":
            return

        if (
            choice.isdecimal()
            and 1 <= int(choice) <= len(cases)
        ):
            case = cases[int(choice) - 1]
            break

        print("Invalid selection.")

    print("\n===== SUPPORT CASE DETAILS =====")
    print(f"Case ID: {case[0]}")
    print(f"Order ID: {case[1]}")
    print(f"Status: {_pretty_status(case[3])}")
    print(f"Created: {case[6]}")

    assigned = (
        "Assigned"
        if case[4]
        else "Awaiting assignment"
    )

    print(f"Assigned staff: {assigned}")
    print(f"Description: {case[2]}")

    if case[5]:
        print(f"Resolution: {case[5]}")


def support_menu(account, store):
    if account.get("role") not in ("buyer", "seller"):
        print("Access denied.")
        return

    while True:
        print("\n===== SUPPORT CENTER =====")
        print("1. Open Support Case")
        print("2. View My Support Cases")
        print("3. Return")

        choice = input(
            "Select an option (1-3): "
        ).strip()

        if choice == "1":
            open_support_case(account, store)

        elif choice == "2":
            view_support_cases(account, store)

        elif choice == "3":
            return

        else:
            print("Invalid selection.")