
"""Buyer order placement and buyer/seller-scoped order views."""

from helpers import ask_quantity
from listings import browse_listings


def place_order(account, store):
    if account["role"] != "buyer":
        print("Only buyers can place orders.")
        return

    print("\n===== PLACE AN ORDER =====")

    browse_listings(store)

    while True:
        value = input(
            "Enter Listing ID (or 0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            listing_id = int(value)

        except ValueError:
            print("Please enter a valid listing ID.")
            continue

        listing = store.listings.get(listing_id)

        if listing is None:
            print("Listing not found. Please try again.")

        elif listing["quantity"] == 0:
            print("This product is out of stock.")

        else:
            break

    while True:
        quantity = ask_quantity(
            "How many would you like? ",
            minimum=1
        )

        if quantity <= listing["quantity"]:
            break

        print(f"Only {listing['quantity']} available.")

    total = listing["price"] * quantity

    print("\n===== ORDER SUMMARY =====")
    print(f"Product: {listing['name']}")
    print(f"Quantity: {quantity}")
    print(f"Unit price: ${listing['price']:.2f}")
    print(f"Total: ${total:.2f}")

    while True:
        confirm = input(
            "Confirm order? (y/n): "
        ).strip().lower()

        if confirm in ("y", "n"):
            break

        print("Please enter y or n.")

    if confirm == "n":
        print("\nOrder cancelled.")
        return

    order_id = store.next_order_id
    store.next_order_id += 1

    store.orders[order_id] = {
        "id": order_id,
        "buyer_email": account["email"],
        "seller_email": listing["seller_email"],
        "listing_id": listing_id,
        "product_name": listing["name"],
        "quantity": quantity,
        "unit_price": listing["price"],
        "total": total,
        "status": "Placed",
    }

    listing["quantity"] -= quantity

    print("\nOrder placed successfully!")
    print(f"Order ID: {order_id}")
    print(f"Total: ${total:.2f}")
    print("No real payment was processed.")


def view_orders(account, store):
    print("\n========== ORDERS ==========")

    found = False

    for order in store.orders.values():

        if account["role"] == "buyer":
            if order["buyer_email"] != account["email"]:
                continue

        elif account["role"] == "seller":
            if order["seller_email"] != account["email"]:
                continue

        else:
            print("This account cannot view orders.")
            return

        found = True

        print("--------------------------------------")
        print(f"Order ID: {order['id']}")
        print(f"Product: {order['product_name']}")
        print(f"Quantity: {order['quantity']}")
        print(f"Unit price: ${order['unit_price']:.2f}")
        print(f"Total: ${order['total']:.2f}")
        print(f"Status: {order['status']}")

    if not found:
        print("No orders found.")

    print("================================")


# =========================
# SELLER ORDER FULFILLMENT
# =========================

def fulfill_order(account, store):
    # Only sellers can fulfill orders
    if account["role"] != "seller":
        print("Only sellers can fulfill orders.")
        return

    print("\n===== FULFILL AN ORDER =====")

    # Show orders belonging to this seller
    view_orders(account, store)

    while True:
        order_input = input(
            "\nEnter Order ID (or 0 to cancel): "
        ).strip()

        if order_input == "0":
            return

        try:
            order_id = int(order_input)

        except ValueError:
            print("Please enter a valid order ID.")
            continue

        order = store.orders.get(order_id)

        # Prevent sellers from accessing other sellers' orders
        if (
            order is None
            or order["seller_email"] != account["email"]
        ):
            print("Order not found or not assigned to you.")
            continue

        break

    print("\n===== ORDER DETAILS =====")
    print(f"Order ID: {order['id']}")
    print(f"Product: {order['product_name']}")
    print(f"Quantity: {order['quantity']}")
    print(f"Current Status: {order['status']}")

    # Enforce the correct order status progression
    if order["status"] == "Placed":
        next_status = "Shipped"

    elif order["status"] == "Shipped":
        next_status = "Delivered"

    elif order["status"] == "Delivered":
        print("\nThis order has already been delivered.")
        return

    else:
        print("\nThis order cannot be updated.")
        return

    print(f"\nNext available status: {next_status}")

    while True:
        confirm = input(
            f"Update order to {next_status}? (y/n): "
        ).strip().lower()

        if confirm == "y":
            order["status"] = next_status
            print(f"\nOrder #{order_id} updated to {next_status}!")
            return

        elif confirm == "n":
            print("\nOrder update cancelled.")
            return

        else:
            print("Please enter y or n.")
