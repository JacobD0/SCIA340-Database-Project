
"""Simulated card payments for the marketplace.

Only fictional test card details are accepted.
Never use real card numbers, expiration dates, or CVVs.
"""

import uuid

import psycopg2
from psycopg2.extras import Json

from database import database_connection


# =========================
# FICTIONAL TEST CARDS
# =========================

DEMO_CARDS = {
    "1": {
        "name": "Credit Card",
        "method": "demo_credit",
        "number": "4242424242424242",
        "last_four": "4242"
    },
    "2": {
        "name": "Debit Card",
        "method": "demo_debit",
        "number": "5555555555551234",
        "last_four": "1234"
    }
}

DEMO_EXPIRATION = "12/30"
DEMO_CVV = "123"


# =========================
# COLLECT TEST CARD DETAILS
# =========================

def collect_demo_card():

    print("\n========== PAYMENT INFORMATION ==========")

    # =========================
    # SELECT PAYMENT METHOD
    # =========================

    while True:
        print("\n1. Credit Card")
        print("2. Debit Card")
        print("0. Cancel Checkout")

        choice = input("Payment method: ").strip()

        if choice == "0":
            print("Payment cancelled.")
            return None

        if choice in DEMO_CARDS:
            break

        print("\nInvalid payment method. Try again.")

    method = DEMO_CARDS[choice]

    print("\n========== TEST CARD INFORMATION ==========")
    print("Only fictional demonstration cards are accepted.")
    print("Do not enter real financial information.")

    if choice == "1":
        print("Test Card: 4242 4242 4242 4242")
    else:
        print("Test Card: 5555 5555 5555 1234")

    print("Expiration Date: 12/30")
    print("CVV: 123")
    print("\nEnter 0 at any prompt to cancel.")

    # =========================
    # CARD NUMBER - RETRY LOOP
    # =========================

    while True:

        card_number = input(
            "\nEnter Card Number: "
        ).strip()

        if card_number == "0":
            print("Payment cancelled.")
            return None

        card_number = (
            card_number
            .replace(" ", "")
            .replace("-", "")
        )

        if card_number == method["number"]:
            print("Card number accepted.")
            break

        print("\nInvalid fictional test card number.")
        print("Please try again or enter 0 to cancel.")

    # =========================
    # EXPIRATION DATE - RETRY LOOP
    # =========================

    while True:

        expiration = input(
            "\nExpiration Date (MM/YY): "
        ).strip()

        if expiration == "0":
            print("Payment cancelled.")
            return None

        if expiration == DEMO_EXPIRATION:
            print("Expiration date accepted.")
            break

        print("\nInvalid test expiration date.")
        print("Please try again or enter 0 to cancel.")

    # =========================
    # CVV - RETRY LOOP
    # =========================

    while True:

        cvv = input(
            "\nEnter CVV: "
        ).strip()

        if cvv == "0":
            print("Payment cancelled.")
            return None

        if cvv == DEMO_CVV:
            print("CVV accepted.")
            break

        print("\nInvalid test CVV.")
        print("Please try again or enter 0 to cancel.")

    # Do not include entered values in the result.
    del card_number
    del expiration
    del cvv

    print("\nTest card information accepted!")

    return {
        "name": method["name"],
        "method": method["method"],
        "last_four": method["last_four"]
    }


# =========================
# PROCESS SIMULATED PAYMENT
# =========================

def run_demo_checkout(account, cart, estimated_total):
    """Process a fictional payment through Neon."""

    if (
        account.get("role") != "buyer"
        or not account.get("user_id")
    ):
        print("Only buyers can make payments.")
        return None

    print("\n========== SECURE DEMO CHECKOUT ==========")
    print(f"Estimated Total: ${estimated_total:.2f}")

    # Collect fictional payment details
    card = collect_demo_card()

    if card is None:
        return None

    # =========================
    # PAYMENT SUMMARY
    # =========================

    print("\n========== PAYMENT SUMMARY ==========")
    print(f"Payment Method: {card['name']}")
    print(f"Card Number: **** **** **** {card['last_four']}")
    print(f"Total: ${estimated_total:.2f}")
    print("=====================================")

    # =========================
    # PAYMENT SIMULATION
    # =========================

    while True:
        print("\nSIMULATION MODE")
        print("1. Simulate Approved Payment")
        print("2. Simulate Declined Payment")
        print("0. Cancel")

        simulation_choice = input("Choose: ").strip()

        if simulation_choice == "1":
            simulation = "approve"
            break

        elif simulation_choice == "2":
            simulation = "decline"
            break

        elif simulation_choice == "0":
            print("Payment cancelled.")
            return None

        else:
            print("Invalid selection. Please try again.")

    # =========================
    # FINAL CONFIRMATION
    # =========================

    while True:
        confirm = input(
            "\nConfirm simulated payment? (y/n): "
        ).strip().lower()

        if confirm == "y":
            break

        elif confirm == "n":
            print("Payment cancelled.")
            return None

        else:
            print("Please enter y or n.")

    # =========================
    # PREPARE DATABASE CART
    # =========================

    items = [
        {
            "listing_id": str(listing_id),
            "quantity": int(item["quantity"])
        }
        for listing_id, item in sorted(cart.items())
    ]

    # Reuse this ID on database retries.
    request_id = str(uuid.uuid4())

    # =========================
    # DATABASE PAYMENT FUNCTION
    # =========================

    while True:
        try:
            with database_connection(
                user_id=account["user_id"]
            ) as conn:

                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT
                            order_id::text,
                            payment_id::text,
                            payment_status,
                            total_amount,
                            provider_reference
                        FROM public.demo_checkout(
                            %s::jsonb,
                            %s::text,
                            %s::text,
                            %s::uuid
                        )
                    """, (
                        Json(items),
                        card["method"],
                        simulation,
                        request_id
                    ))

                    result = cur.fetchone()

            break

        except psycopg2.Error as error:
            print("\nPayment operation failed.")
            print("SQLSTATE:", error.pgcode)

        except (RuntimeError, ValueError):
            print("\nUnable to process payment.")

        retry = input(
            "Retry the same payment request? (y/n): "
        ).strip().lower()

        if retry != "y":
            print("Payment outcome not confirmed.")
            print("Check Neon before starting another checkout.")
            return None

    if result is None:
        print("No payment result returned.")
        return None

    (
        order_id,
        payment_id,
        status,
        total,
        reference
    ) = result

    # =========================
    # PAYMENT RESULT
    # =========================

    print("\n========== PAYMENT RESULT ==========")

    print(f"Payment Method: {card['name']}")
    print(f"Card: **** **** **** {card['last_four']}")
    print(f"Verified Total: ${total:.2f}")
    print(f"Payment Reference: {reference}")

    if status == "completed":
        print("\nPAYMENT SUCCESSFUL!")
        print("Your order has been placed.")

    elif status == "failed":
        print("\nPAYMENT DECLINED!")
        print("No inventory was deducted.")

    else:
        print(f"\nPayment Status: {status}")

    print("\nNo real payment was processed.")
    print("====================================")

    return {
        "order_id": order_id,
        "payment_id": payment_id,
        "status": status,
        "total": total,
        "reference": reference
    }


# =========================
# VIEW PAYMENT HISTORY
# =========================

def view_payment_history(account):
    """Show payment history for the signed-in buyer."""

    if (
        account.get("role") != "buyer"
        or not account.get("user_id")
    ):
        print("Only buyers can view payment history.")
        return

    try:
        with database_connection(
            user_id=account["user_id"]
        ) as conn:

            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        pt.provider_reference,
                        pt.payment_method,
                        pt.display_last_four,
                        pt.payment_amount,
                        pt.payment_status,
                        pt.created_at,
                        o.order_status
                    FROM public.payment_tokens AS pt

                    JOIN public.orders AS o
                        ON o.order_id = pt.order_id

                    WHERE o.buyer_id = %s::uuid

                    ORDER BY pt.created_at DESC
                    LIMIT 20
                """, (account["user_id"],))

                payments = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print("Unable to retrieve payment history.")
        return

    print("\n========== PAYMENT HISTORY ==========")

    if not payments:
        print("No payments found.")
        return

    for (
        reference,
        method,
        last_four,
        amount,
        status,
        created_at,
        order_status
    ) in payments:

        print("\n-----------------------------------")
        print(f"Reference: {reference}")
        print(f"Method: {method or 'Legacy demo payment'}")
        print(f"Card: **** {last_four or '----'}")

        if amount is not None:
            print(f"Amount: ${amount:.2f}")
        else:
            print("Amount: Not recorded")

        print(f"Payment Status: {status}")
        print(f"Order Status: {order_status}")
        print(f"Date: {created_at}")

    print("-----------------------------------")
