
"""Neon-backed checkout, order history, and seller fulfillment."""

import psycopg2
from decimal import Decimal

from database import database_connection
from helpers import ask_quantity
from listings import browse_listings
from payments import run_demo_checkout


STATUS_LABELS = {
    "pending": "Pending",
    "paid": "Placed (simulated payment)",
    "shipped": "Shipped",
    "completed": "Delivered",
    "cancelled": "Cancelled",
}


# =========================
# LOAD ORDERS FROM NEON
# =========================

def refresh_orders(account, store):
    """Load this user's orders from Neon."""

    role = account.get("role")
    user_id = account.get("user_id")

    if role not in ("buyer", "seller") or not user_id:
        print("This account cannot load Neon orders.")
        return False

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        o.order_id::text,
                        o.order_status,
                        o.total_amount,
                        buyer.email,
                        seller.email,
                        oi.order_item_id::text,
                        oi.listing_id::text,
                        l.title,
                        oi.quantity,
                        oi.unit_price
                    FROM public.orders o
                    JOIN public.users buyer
                        ON buyer.user_id = o.buyer_id
                    JOIN public.order_items oi
                        ON oi.order_id = o.order_id
                    JOIN public.listings l
                        ON l.listing_id = oi.listing_id
                    JOIN public.users seller
                        ON seller.user_id = oi.seller_id
                    WHERE (
                        %s = 'buyer'
                        AND o.buyer_id = %s::uuid
                    )
                    OR (
                        %s = 'seller'
                        AND oi.seller_id = %s::uuid
                    )
                    ORDER BY
                        o.created_at,
                        o.order_id,
                        oi.order_item_id
                """, (
                    role,
                    user_id,
                    role,
                    user_id
                ))

                rows = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print("Could not retrieve orders from Neon.")
        return False

    loaded = {}

    for (
        db_id,
        status,
        total,
        buyer_email,
        seller_email,
        item_id,
        listing_id,
        title,
        qty,
        price
    ) in rows:

        if db_id not in store.order_menu_ids:
            store.order_menu_ids[db_id] = store.next_order_menu_id
            store.next_order_menu_id += 1

        number = store.order_menu_ids[db_id]

        if number not in loaded:
            loaded[number] = {
                "id": number,
                "database_id": db_id,
                "buyer_email": buyer_email,
                "seller_email": seller_email,
                "items": [],
                "total": total,
                "status": {
                    "paid": "Placed",
                    "pending": "Pending",
                    "shipped": "Shipped",
                    "completed": "Delivered",
                    "cancelled": "Cancelled"
                }.get(status, status),
                "database_status": status,
                "product_name": ""
            }

        loaded[number]["items"].append({
            "order_item_id": item_id,
            "listing_id": listing_id,
            "product_name": title,
            "quantity": qty,
            "unit_price": price,
            "line_total": price * qty
        })

    for order in loaded.values():
        order["product_name"] = ", ".join(
            item["product_name"]
            for item in order["items"]
        )

    store.orders = loaded
    return True


# =========================
# PLACE AN ORDER
# =========================

def place_order(account, store):
    """Build a cart and process a simulated payment."""

    if (
        account.get("role") != "buyer"
        or not account.get("user_id")
    ):
        print("Only registered buyers can place orders.")
        return

    if not browse_listings(account,store):
        return

    cart = {}
    seller_id = None

    while True:
        print("\n===== SHOPPING CART =====")

        if not cart:
            print("Cart is empty.")
        else:
            for item in cart.values():
                print(
                    f"{item['title']}: "
                    f"{item['quantity']} x "
                    f"${item['price']:.2f}"
                )

        print("\nEnter a listing number to add a product.")
        print("R = Remove a product")
        print("0 = Checkout")
        print("C = Cancel")

        selection = input("Choice: ").strip().lower()

        # =========================
        # CANCEL CART
        # =========================

        if selection == "c":
            print("Checkout cancelled.")
            print("No inventory was changed.")
            return

        # =========================
        # REMOVE PRODUCT
        # =========================

        if selection == "r":
            try:
                number = int(
                    input("Listing number to remove: ").strip()
                )
            except ValueError:
                print("Enter a valid listing number.")
                continue

            selected = store.listings.get(number)

            if (
                selected
                and selected["database_id"] in cart
            ):
                del cart[selected["database_id"]]

                if not cart:
                    seller_id = None

                print("Item removed.")
            else:
                print("That item is not in the cart.")

            continue

        # =========================
        # PROCEED TO CHECKOUT
        # =========================

        if selection == "0":
            if cart:
                break

            print("Add a product first.")
            continue

        # =========================
        # ADD PRODUCT
        # =========================

        try:
            listing_number = int(selection)
        except ValueError:
            print("Invalid selection.")
            continue

        listing = store.listings.get(listing_number)

        if listing is None or listing["quantity"] <= 0:
            print("Listing not found or out of stock.")
            continue

        if (
            seller_id is not None
            and seller_id != listing["seller_id"]
        ):
            print(
                "One order can contain products "
                "from only one seller."
            )
            continue

        if listing["seller_id"] == account["user_id"]:
            print("You cannot purchase your own listing.")
            continue

        quantity = ask_quantity(
            "Quantity: ",
            minimum=1
        )

        if quantity > listing["quantity"]:
            print("Not enough stock available.")
            continue

        seller_id = listing["seller_id"]

        cart[listing["database_id"]] = {
            "title": listing["name"],
            "price": listing["price"],
            "quantity": quantity
        }

        print("Cart updated.")

    # =========================
    # ORDER SUMMARY
    # =========================

    estimated = sum(
        (
            item["price"] * item["quantity"]
            for item in cart.values()
        ),
        Decimal("0.00")
    )

    print("\n========== ORDER SUMMARY ==========")

    for item in cart.values():
        line_total = item["price"] * item["quantity"]

        print(
            f"{item['title']}: "
            f"{item['quantity']} x "
            f"${item['price']:.2f} "
            f"= ${line_total:.2f}"
        )

    print("-----------------------------------")
    print(f"Estimated Total: ${estimated:.2f}")
    print("===================================")

    # =========================
    # SIMULATED PAYMENT
    # =========================

    result = run_demo_checkout(
        account,
        cart,
        estimated
    )

    if result is None:
        return

    # =========================
    # PAYMENT DECLINED
    # =========================

    if result["status"] != "completed":
        print("\nOrder was not paid.")
        print("No inventory was deducted.")
        return

    # =========================
    # PAYMENT APPROVED
    # =========================

    print("\nUpdating your order history...")

    if refresh_orders(account, store):
        order_id = result["order_id"]

        if order_id in store.order_menu_ids:
            print(
                "Order number:",
                store.order_menu_ids[order_id]
            )

        print("Your order is now available in My Orders.")


# =========================
# VIEW ORDER HISTORY
# =========================

def view_orders(account, store):
    """Display buyer or seller orders."""

    if not refresh_orders(account, store):
        return

    print("\n========== MY ORDERS ==========")

    if not store.orders:
        print("No orders found.")
        return

    for order in store.orders.values():
        status = STATUS_LABELS.get(
            order["database_status"],
            order["database_status"]
        )

        print(f"\nOrder #{order['id']} - {status}")

        print("-----------------------------------")

        for item in order["items"]:
            print(
                f"  {item['product_name']}: "
                f"{item['quantity']} x "
                f"${item['unit_price']:.2f} "
                f"= ${item['line_total']:.2f}"
            )

        print(f"  TOTAL: ${order['total']:.2f}")

    print("\n==================================")


# =========================
# SELLER ORDER FULFILLMENT
# =========================

def fulfill_order(account, store):
    """Allow a seller to advance an eligible order."""

    if (
        account.get("role") != "seller"
        or not account.get("user_id")
    ):
        print("Only sellers can fulfill orders.")
        return

    view_orders(account, store)

    if not store.orders:
        return

    try:
        number = int(
            input("Order number (0 to cancel): ").strip()
        )
    except ValueError:
        print("Invalid order number.")
        return

    if number == 0:
        return

    order = store.orders.get(number)

    if (
        order is None
        or order["seller_email"].lower()
        != account["email"].lower()
    ):
        print("Order not found or access denied.")
        return

    status = order["database_status"]

    transitions = {
        "paid": "shipped",
        "shipped": "completed"
    }

    if status not in transitions:
        print("This order cannot be advanced.")
        return

    next_status = transitions[status]

    print(f"\nOrder #{number}")
    print(f"Current status: {STATUS_LABELS[status]}")
    print(f"Next status: {STATUS_LABELS[next_status]}")

    confirm = input(
        f"Mark order as {STATUS_LABELS[next_status]}? (y/n): "
    ).strip().lower()

    if confirm != "y":
        print("No changes made.")
        return

    # =========================
    # UPDATE ORDER IN NEON
    # =========================

    try:
        with database_connection(
            user_id=account["user_id"]
        ) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE public.orders o
                    SET order_status = %s
                    WHERE o.order_id = %s::uuid
                      AND o.order_status = %s

                      AND EXISTS (
                          SELECT 1
                          FROM public.order_items oi
                          WHERE oi.order_id = o.order_id
                            AND oi.seller_id = %s::uuid
                      )

                      AND NOT EXISTS (
                          SELECT 1
                          FROM public.order_items oi
                          WHERE oi.order_id = o.order_id
                            AND oi.seller_id <> %s::uuid
                      )

                      AND EXISTS (
                          SELECT 1
                          FROM public.users u
                          WHERE u.user_id = %s::uuid
                            AND u.account_type = 'seller'
                            AND u.account_status = 'active'
                      )

                    RETURNING o.order_id
                """, (
                    next_status,
                    order["database_id"],
                    status,
                    account["user_id"],
                    account["user_id"],
                    account["user_id"]
                ))

                updated = cur.fetchone()

    except (psycopg2.Error, RuntimeError):
        print("Could not update the order in Neon.")
        return

    if not updated:
        print(
            "Order changed or you are not authorized "
            "to fulfill it."
        )
        return

    print(
        f"Order #{number} marked "
        f"{STATUS_LABELS[next_status]}!"
    )

    refresh_orders(account, store)
