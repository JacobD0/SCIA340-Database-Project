
"""Neon-backed checkout, order history and seller fulfillment."""

import uuid
from decimal import Decimal

import psycopg2

from database import database_connection
from helpers import ask_quantity
from listings import browse_listings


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
        with database_connection() as conn:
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
                """, (role, user_id, role, user_id))

                rows = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print("Could not retrieve orders from Neon.")
        return False

    loaded = {}

    for (
        db_id, status, total, buyer_email,
        seller_email, item_id, listing_id,
        title, qty, price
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

    # Cache for older CLI features that aren't migrated yet
    store.orders = loaded
    return True


# =========================
# PLACE AN ORDER
# =========================

def place_order(account, store):
    if (
        account.get("role") != "buyer"
        or not account.get("user_id")
    ):
        print("Only registered buyers can place orders.")
        return

    if not browse_listings(store):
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

        if selection == "c":
            print("Checkout cancelled.")
            print("No inventory was changed.")
            return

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

        if selection == "0":
            if cart:
                break

            print("Add a product first.")
            continue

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
            print("One order can contain products")
            print("from only one seller.")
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

    print("\n===== ORDER SUMMARY =====")

    for item in cart.values():
        print(
            f"{item['title']}: "
            f"{item['quantity']} x "
            f"${item['price']:.2f}"
        )

    print(f"TOTAL: ${estimated:.2f}")

    confirm = input(
        "Confirm fictional purchase? (y/n): "
    ).strip().lower()

    if confirm != "y":
        print("Order cancelled.")
        print("No inventory was changed.")
        return

    # =========================
    # POSTGRESQL TRANSACTION
    # =========================

    try:
        with database_connection() as conn:
            with conn.cursor() as cur:

                # Verify buyer account is active
                cur.execute("""
                    SELECT account_status, account_type
                    FROM public.users
                    WHERE user_id = %s::uuid
                """, (account["user_id"],))

                buyer = cur.fetchone()

                if buyer != ("active", "buyer"):
                    print("Only active buyers can check out.")
                    return

                verified_items = []

                # Lock listings in a consistent order
                for listing_id in sorted(cart):
                    selected = cart[listing_id]

                    cur.execute("""
                        SELECT
                            seller_id::text,
                            title,
                            price,
                            quantity,
                            listing_status
                        FROM public.listings
                        WHERE listing_id = %s::uuid
                        FOR UPDATE
                    """, (listing_id,))

                    row = cur.fetchone()

                    if (
                        row is None
                        or row[0] != seller_id
                        or row[3] < selected["quantity"]
                        or row[4] != "active"
                        or row[2] != selected["price"]
                    ):
                        print("A listing changed or is unavailable.")
                        print("No order was created.")
                        return

                    verified_items.append((
                        listing_id,
                        selected["quantity"],
                        row[2]
                    ))

                # Recalculate total using locked database rows
                verified_total = sum(
                    (
                        price * qty
                        for _, qty, price in verified_items
                    ),
                    Decimal("0.00")
                )

                # Create the order
                cur.execute("""
                    INSERT INTO public.orders (
                        buyer_id,
                        order_status,
                        total_amount
                    )
                    VALUES (
                        %s::uuid,
                        'paid',
                        %s
                    )
                    RETURNING order_id::text
                """, (
                    account["user_id"],
                    verified_total
                ))

                new_id = cur.fetchone()[0]

                # Save each item and reduce inventory
                for listing_id, qty, price in verified_items:
                    cur.execute("""
                        INSERT INTO public.order_items (
                            order_id,
                            listing_id,
                            seller_id,
                            quantity,
                            unit_price
                        )
                        VALUES (
                            %s::uuid,
                            %s::uuid,
                            %s::uuid,
                            %s,
                            %s
                        )
                    """, (
                        new_id,
                        listing_id,
                        seller_id,
                        qty,
                        price
                    ))

                    cur.execute("""
                        UPDATE public.listings
                        SET quantity = quantity - %s
                        WHERE listing_id = %s::uuid
                          AND quantity >= %s
                    """, (
                        qty,
                        listing_id,
                        qty
                    ))

                    if cur.rowcount != 1:
                        raise ValueError(
                            "Insufficient inventory at checkout"
                        )

                # Generate a completely fictional payment reference
                simulated_reference = (
                    "SIM-" + uuid.uuid4().hex
                )

                cur.execute("""
                    INSERT INTO public.payment_tokens (
                        order_id,
                        provider_reference,
                        payment_status
                    )
                    VALUES (
                        %s::uuid,
                        %s,
                        'authorized'
                    )
                """, (
                    new_id,
                    simulated_reference
                ))

        # Exiting the transaction commits all changes together

    except (psycopg2.Error, RuntimeError, ValueError):
        print("Checkout failed.")
        print("Neon rolled back the entire transaction.")
        return

    print("\nOrder saved in Neon!")
    print(f"Total: ${verified_total:.2f}")
    print("Payment: SIMULATED authorization only.")
    print("No real payment or money transfer occurred.")

    refresh_orders(account, store)

    if new_id in store.order_menu_ids:
        print(
            f"Order number: {store.order_menu_ids[new_id]}"
        )


# =========================
# VIEW ORDER HISTORY
# =========================

def view_orders(account, store):
    if not refresh_orders(account, store):
        return

    print("\n===== MY ORDERS =====")

    if not store.orders:
        print("No orders found.")

    for order in store.orders.values():
        status = STATUS_LABELS.get(
            order["database_status"],
            order["database_status"]
        )

        print(f"\nOrder #{order['id']} - {status}")

        for item in order["items"]:
            print(
                f"  {item['product_name']}: "
                f"{item['quantity']} x "
                f"${item['unit_price']:.2f} "
                f"= ${item['line_total']:.2f}"
            )

        print(f"  TOTAL: ${order['total']:.2f}")


# =========================
# SELLER ORDER FULFILLMENT
# =========================

def fulfill_order(account, store):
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

    confirm = input(
        f"Mark order as {STATUS_LABELS[next_status]}? (y/n): "
    ).strip().lower()

    if confirm != "y":
        print("No changes made.")
        return

    try:
        with database_connection() as conn:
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
