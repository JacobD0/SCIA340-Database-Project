
"""Buyer-seller private messaging with participant checks."""

from datetime import datetime, timezone
from listings import browse_listings


# =========================
# AUTHORIZATION
# =========================

def is_participant(account, conversation):
    """Allow only the buyer or seller in this conversation."""

    if account["role"] == "buyer":
        return (
            account["email"] == conversation["buyer_email"]
        )

    if account["role"] == "seller":
        return (
            account["email"] == conversation["seller_email"]
        )

    return False


# =========================
# MESSAGE INPUT
# =========================

def get_message_text():
    while True:
        text = input(
            "Message (0 to cancel, max 1000 characters): "
        ).strip()

        if text == "0":
            return None

        if not text:
            print("Message cannot be empty.")
            continue

        if len(text) > 1000:
            print("Message must be 1000 characters or less.")
            continue

        return text


# =========================
# SAVE MESSAGE
# =========================

def save_message(account, conversation, store, text):
    # Check authorization before saving
    if not is_participant(account, conversation):
        print("Conversation not found.")
        return False

    message_id = store.next_message_id
    store.next_message_id += 1

    message = {
        "id": message_id,
        "sender_email": account["email"],
        "text": text,
        "timestamp": datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S UTC")
    }

    conversation["messages"].append(message)

    print("\nMessage sent successfully!")
    return True


# =========================
# START CONVERSATION
# =========================

def start_conversation(account, store):
    if account["role"] != "buyer":
        print("Only buyers can start seller conversations.")
        return

    print("\n===== MESSAGE A SELLER =====")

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
            print("Listing not found.")
            continue

        break

    # Find an existing conversation for this buyer and listing
    for conversation in store.conversations.values():
        if (
            conversation["buyer_email"] == account["email"]
            and conversation["listing_id"] == listing_id
        ):
            print("\nOpening existing conversation.")
            open_conversation(account, conversation, store)
            return

    print(f"\nProduct: {listing['name']}")
    print("Write your first message.")

    text = get_message_text()

    if text is None:
        print("Message cancelled.")
        return

    conversation_id = store.next_conversation_id
    store.next_conversation_id += 1

    conversation = {
        "id": conversation_id,
        "listing_id": listing_id,
        "listing_name": listing["name"],
        "buyer_email": account["email"],
        "seller_email": listing["seller_email"],
        "messages": []
    }

    store.conversations[conversation_id] = conversation

    save_message(account, conversation, store, text)

    print(f"Conversation ID: {conversation_id}")


# =========================
# OPEN CONVERSATION
# =========================

def open_conversation(account, conversation, store):
    # Check authorization on every open
    if not is_participant(account, conversation):
        print("Conversation not found.")
        return

    print("\n===== PRIVATE CONVERSATION =====")
    print(f"Conversation ID: {conversation['id']}")
    print(f"Product: {conversation['listing_name']}")
    print("--------------------------------")

    for message in conversation["messages"]:
        if message["sender_email"] == account["email"]:
            sender = "You"
        elif account["role"] == "buyer":
            sender = "Seller"
        else:
            sender = "Buyer"

        print(f"\n{sender} - {message['timestamp']}")
        print(message["text"])

    print("\n--------------------------------")

    while True:
        reply = input("Reply? (y/n): ").strip().lower()

        if reply == "n":
            return

        if reply == "y":
            text = get_message_text()

            if text is not None:
                save_message(account, conversation, store, text)

            return

        print("Please enter y or n.")


# =========================
# VIEW CONVERSATIONS
# =========================

def view_conversations(account, store):
    print("\n===== MY CONVERSATIONS =====")

    my_conversations = []

    # Display only conversations involving this account
    for conversation in store.conversations.values():
        if is_participant(account, conversation):
            my_conversations.append(conversation)

    if not my_conversations:
        print("You have no conversations.")
        return

    for conversation in my_conversations:
        print("--------------------------------")
        print(f"Conversation ID: {conversation['id']}")
        print(f"Product: {conversation['listing_name']}")
        print(f"Messages: {len(conversation['messages'])}")

    print("--------------------------------")

    while True:
        value = input(
            "Enter Conversation ID (or 0 to return): "
        ).strip()

        if value == "0":
            return

        try:
            conversation_id = int(value)

        except ValueError:
            print("Please enter a valid ID.")
            continue

        conversation = store.conversations.get(
            conversation_id
        )

        # Never reveal whether an unauthorized conversation exists
        if (
            conversation is None
            or not is_participant(account, conversation)
        ):
            print("Conversation not found.")
            continue

        open_conversation(account, conversation, store)
        return


# =========================
# MESSAGING MENU
# =========================

def messages_menu(account, store):
    if account["role"] not in ("buyer", "seller"):
        print("Messaging access denied.")
        return

    while True:
        print("\n===== PRIVATE MESSAGING =====")
        print("1. View My Conversations")

        if account["role"] == "buyer":
            print("2. Message a Seller")
            print("3. Return to Buyer Menu")
        else:
            print("2. Return to Seller Menu")

        choice = input("Select an option: ").strip()

        if choice == "1":
            view_conversations(account, store)

        elif choice == "2" and account["role"] == "buyer":
            start_conversation(account, store)

        elif (
            choice == "3" and account["role"] == "buyer"
        ) or (
            choice == "2" and account["role"] == "seller"
        ):
            return

        else:
            print("Invalid selection.")
