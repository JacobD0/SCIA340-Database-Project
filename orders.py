
"""Multi-item orders using temporary in-memory storage."""

from decimal import Decimal
from helpers import ask_quantity
from listings import browse_listings


# =========================
# CALCULATE SHOPPING CART TOTAL
# =========================

def cart_total(cart, store):
    return sum(
        (
            store.listings[listing_id]["price"] * quantity
            for listing_id, quantity in cart.items()
        ),
        Decimal("0.00")
    )


# =========================
# PLACE AN ORDER
# =========================

def place_order(account, store):
    if (
        account["role"] != "buyer"
        or not account.get("active", True)
    ):
        print("Only active buyers can place orders.")
        return

    print("\n===== CREATE AN ORDER =====")
    print("You can add multiple products from the same seller.")

    browse_listings(store)

    # Temporary shopping cart
    # Listing ID -> quantity
    cart = {}
    seller_email = None

    while True:
        print("\n===== YOUR CART =====")

        if cart:
            for listing_id, quantity in cart.items():
                listing = store.listings[listing_id]
                subtotal = listing["price"] * quantity

                print(
                    f"#{listing_id}: {listing['name']} "
                    f"x {quantity} = ${subtotal:.2f}"
                )

            print(f"Estimated total: ${cart_total(cart, store):.2f}")

        else:
            print("Your cart is empty.")

        print("\nOptions:")
        print("Enter a Listing ID to add or change quantity")
        print("R = Remove a product")
        print("0 = Checkout")
        print("C = Cancel order")

        value = input("Select an option: ").strip().lower()

        # Cancel without purchasing
        if value == "c":
            print("Order cancelled.")
            print("No inventory was changed.")
            return

        # Remove a product from the cart
        if value == "r":
            if not cart:
                print("Your cart is already empty.")
                continue

            selected = input("Listing ID to remove: ").strip()

            try:
                remove_id = int(selected)
            except ValueError:
                print("Enter a valid Listing ID.")
                continue

            if remove_id in cart:
                del cart[remove_id]

                if not cart:
                    seller_email = None

                print("Product removed from cart.")
            else:
                print("That product is not in your cart.")

            continue

        # Proceed to checkout
        if value == "0":
            if not cart:
                print("Add at least one product first.")
                continue

            break

        # Add or change a product
        try:
            listing_id = int(value)
        except ValueError:
            print("Invalid selection.")
            continue

        listing = store.listings.get(listing_id)

        if listing is None:
            print("Listing not found.")
            continue

        if listing["quantity"] < 1:
            print("This product is out of stock.")
            continue

        # Keep each order associated with one seller
        if (
            seller_email is not None
            and listing["seller_email"] != seller_email
        ):
            print("\nThis cart can only contain products")
            print("from the same seller.")
            print("Finish this order before buying")
            print("from another seller.")
            continue

        quantity = ask_quantity(
            "Quantity (replaces previous quantity): ",
            minimum=1
        )

        if quantity > listing["quantity"]:
            print(f"Only {listing['quantity']} available.")
            print("Cart was not changed.")
            continue

        cart[listing_id] = quantity
        seller_email = listing["seller_email"]

        print("Shopping cart updated!")

    # =========================
    # VALIDATE ALL ITEMS
    # =========================

    items = []

    for listing_id, quantity in cart.items():
        listing = store.listings.get(listing_id)

        if (
            listing is None
            or listing["seller_email"] != seller_email
            or listing["quantity"] < quantity
        ):
            print("\nA product is no longer available.")
            print("No order was created.")
            return

        price = listing["price"]

        items.append({
            "listing_id": listing_id,
            "product_name": listing["name"],
            "quantity": quantity,
            "unit_price": price,
            "line_total": price * quantity
        })

    # Calculate total from all order items
    total = sum(
        (item["line_total"] for item in items),
        Decimal("0.00")
    )

    # =========================
    # DISPLAY ORDER SUMMARY
    # =========================

    print("\n===== ORDER SUMMARY =====")

    for item in items:
        print(
            f"{item['product_name']} | "
            f"{item['quantity']} x "
            f"${item['unit_price']:.2f} = "
            f"${item['line_total']:.2f}"
        )

    print("-----------------------------")
    print(f"TOTAL: ${total:.2f}")

    while True:
        confirm = input(
            "Confirm order? (y/n): "
        ).strip().lower()

        if confirm in ("y", "n"):
            break

        print("Please enter y or n.")

    if confirm == "n":
        print("Order cancelled.")
        print("No inventory was changed.")
        return

    # Final availability and price check
    for item in items:
        listing = store.listings.get(item["listing_id"])

        if (
            listing is None
            or listing["seller_email"] != seller_email
            or listing["quantity"] < item["quantity"]
            or listing["price"] != item["unit_price"]
        ):
            print("\nA listing changed during checkout.")
            print("No order was created.")
            return

    # =========================
    # SAVE ORDER
    # =========================

    order_id = store.next_order_id
    store.next_order_id += 1

    store.orders[order_id] = {
        "id": order_id,
        "buyer_email": account["email"],
        "seller_email": seller_email,
        "items": items,
        "total": total,
        "status": "Placed",

        # Compatibility with existing support.py
        "product_name": ", ".join(
            item["product_name"] for item in items
        )
    }

    # Reduce available stock
    for item in items:
        listing_id = item["listing_id"]

        store.listings[listing_id]["quantity"] -= (
            item["quantity"]
        )

    print("\nOrder placed successfully!")
    print(f"Order ID: {order_id}")
    print(f"Total: ${total:.2f}")
    print("No real payment was processed.")


# =========================
# VIEW ORDERS
# =========================

def view_orders(account, store):
    if account["role"] not in ("buyer", "seller"):
        print("Access denied.")
        return

    print("\n========== ORDERS ==========")

    found = False

    for order in store.orders.values():

        # Buyers only see their own orders
        if account["role"] == "buyer":
            if order["buyer_email"] != account["email"]:
                continue

        # Sellers only see orders for their products
        elif account["role"] == "seller":
            if order["seller_email"] != account["email"]:
                continue

        found = True

        print("--------------------------------")
        print(f"Order ID: {order['id']}")
        print(f"Status: {order['status']}")

        for item in order["items"]:
            print(
                f"Listing #{item['listing_id']}: "
                f"{item['product_name']}"
            )
            print(
                f"  {item['quantity']} x "
                f"${item['unit_price']:.2f} "
                f"= ${item['line_total']:.2f}"
            )

        print(f"Order Total: ${order['total']:.2f}")

    if not found:
        print("No orders found.")

    print("================================")


# =========================
# SELLER ORDER FULFILLMENT
# =========================

def fulfill_order(account, store):
    if (
        account["role"] != "seller"
        or not account.get("active", True)
    ):
        print("Only active sellers can fulfill orders.")
        return

    print("\n===== FULFILL AN ORDER =====")

    view_orders(account, store)

    while True:
        value = input(
            "Enter Order ID (or 0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            order_id = int(value)
        except ValueError:
            print("Please enter a valid Order ID.")
            continue

        order = store.orders.get(order_id)

        # Prevent unauthorized fulfillment
        if (
            order is None
            or order["seller_email"] != account["email"]
        ):
            print("Order not found or not assigned to you.")
            continue

        break

    print(f"\nOrder #{order_id}")
    print(f"Current Status: {order['status']}")

    # Enforce order progression
    if order["status"] == "Placed":
        next_status = "Shipped"

    elif order["status"] == "Shipped":
        next_status = "Delivered"

    else:
        print("This order cannot be advanced further.")
        return

    while True:
        answer = input(
            f"Update all items to {next_status}? (y/n): "
        ).strip().lower()

        if answer == "y":
            order["status"] = next_status

            print(
                f"\nOrder #{order_id} "
                f"updated to {next_status}!"
            )
            return

        elif answer == "n":
            print("No changes made.")
            return

        else:
            print("Please enter y or n.")
