
"""Buyer-seller private messaging stored in Neon PostgreSQL."""

import psycopg2

from database import database_connection
from listings import browse_listings


# =========================
# AUTHORIZATION
# =========================

def is_participant(account, conversation):
    """Allow only the buyer or seller in this conversation."""

    user_id = account.get("user_id")

    if not user_id:
        return False

    return user_id in (
        conversation["buyer_id"],
        conversation["seller_id"]
    )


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
# LOAD CONVERSATIONS
# =========================

def load_conversations(account):
    user_id = account.get("user_id")

    if not user_id:
        return None

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        m.listing_id::text,
                        m.sender_id::text,
                        m.recipient_id::text,
                        m.message_content,
                        m.sent_at,
                        COALESCE(l.title, 'Unavailable listing')
                    FROM public.messages AS m
                    LEFT JOIN public.listings AS l
                        ON l.listing_id = m.listing_id
                    WHERE
                        m.listing_id IS NOT NULL
                        AND (
                            m.sender_id = %s::uuid
                            OR m.recipient_id = %s::uuid
                        )
                    ORDER BY m.sent_at
                """, (user_id, user_id))

                rows = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print("Unable to load conversations from Neon.")
        return None

    conversations = {}

    for row in rows:
        listing_id = row[0]
        sender_id = row[1]
        recipient_id = row[2]
        message_text = row[3]
        timestamp = row[4]
        listing_name = row[5]

        other_user_id = (
            recipient_id if sender_id == user_id else sender_id
        )

        conversation_key = (listing_id, other_user_id)

        if conversation_key not in conversations:
            if account["role"] == "buyer":
                buyer_id = user_id
                seller_id = other_user_id
            else:
                buyer_id = other_user_id
                seller_id = user_id

            conversations[conversation_key] = {
                "id": len(conversations) + 1,
                "listing_id": listing_id,
                "listing_name": listing_name,
                "buyer_id": buyer_id,
                "seller_id": seller_id,
                "messages": []
            }

        conversations[conversation_key]["messages"].append({
            "sender_id": sender_id,
            "text": message_text,
            "timestamp": timestamp
        })

    return {
        conversation["id"]: conversation
        for conversation in conversations.values()
    }


# =========================
# SAVE MESSAGE
# =========================

def save_message(account, conversation, text):
    if not is_participant(account, conversation):
        print("Conversation not found.")
        return False

    user_id = account["user_id"]

    if account["role"] == "buyer":
        recipient_id = conversation["seller_id"]
    else:
        recipient_id = conversation["buyer_id"]

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO public.messages (
                        sender_id,
                        recipient_id,
                        listing_id,
                        message_content
                    )
                    VALUES (
                        %s::uuid,
                        %s::uuid,
                        %s::uuid,
                        %s
                    )
                """, (
                    user_id,
                    recipient_id,
                    conversation["listing_id"],
                    text
                ))

    except (psycopg2.Error, RuntimeError):
        print("Unable to save message to Neon.")
        return False

    print("\nMessage sent successfully!")
    return True


# =========================
# LOAD CONVERSATION MESSAGES
# =========================

def refresh_conversation(account, conversation):
    if not is_participant(account, conversation):
        return False

    user_id = account["user_id"]

    try:
        with database_connection(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        sender_id::text,
                        message_content,
                        sent_at
                    FROM public.messages
                    WHERE listing_id = %s::uuid
                      AND (
                          (
                              sender_id = %s::uuid
                              AND recipient_id = %s::uuid
                          )
                          OR
                          (
                              sender_id = %s::uuid
                              AND recipient_id = %s::uuid
                          )
                      )
                    ORDER BY sent_at
                """, (
                    conversation["listing_id"],
                    conversation["buyer_id"],
                    conversation["seller_id"],
                    conversation["seller_id"],
                    conversation["buyer_id"]
                ))

                rows = cur.fetchall()

    except (psycopg2.Error, RuntimeError):
        print("Unable to load messages from Neon.")
        return False

    conversation["messages"] = [
        {
            "sender_id": row[0],
            "text": row[1],
            "timestamp": row[2]
        }
        for row in rows
    ]

    return True


# =========================
# START CONVERSATION
# =========================

def start_conversation(account, store):
    if account["role"] != "buyer":
        print("Only buyers can start seller conversations.")
        return

    print("\n===== MESSAGE A SELLER =====")

    if not browse_listings(account, store):
        return

    while True:
        value = input(
            "Enter Listing ID (or 0 to cancel): "
        ).strip()

        if value == "0":
            return

        try:
            listing_number = int(value)

        except ValueError:
            print("Please enter a valid listing ID.")
            continue

        listing = store.listings.get(listing_number)

        if listing is None:
            print("Listing not found.")
            continue

        if listing["seller_id"] == account["user_id"]:
            print("You cannot message yourself.")
            continue

        break

    conversations = load_conversations(account)

    if conversations is None:
        return

    for conversation in conversations.values():
        if (
            conversation["listing_id"] == listing["database_id"]
            and conversation["seller_id"] == listing["seller_id"]
        ):
            print("\nOpening existing conversation.")
            open_conversation(account, conversation)
            return

    conversation = {
        "id": None,
        "listing_id": listing["database_id"],
        "listing_name": listing["name"],
        "buyer_id": account["user_id"],
        "seller_id": listing["seller_id"],
        "messages": []
    }

    print(f"\nProduct: {listing['name']}")
    print("Write your first message.")

    text = get_message_text()

    if text is None:
        print("Message cancelled.")
        return

    save_message(account, conversation, text)


# =========================
# OPEN CONVERSATION
# =========================

def open_conversation(account, conversation):
    if not is_participant(account, conversation):
        print("Conversation not found.")
        return

    if not refresh_conversation(account, conversation):
        return

    print("\n===== PRIVATE CONVERSATION =====")
    print(f"Product: {conversation['listing_name']}")
    print("--------------------------------")

    for message in conversation["messages"]:
        if message["sender_id"] == account["user_id"]:
            sender = "You"
        elif account["role"] == "buyer":
            sender = "Seller"
        else:
            sender = "Buyer"

        timestamp = message["timestamp"]

        print(f"\n{sender} - {timestamp}")
        print(message["text"])

    print("\n--------------------------------")

    while True:
        reply = input("Reply? (y/n): ").strip().lower()

        if reply == "n":
            return

        if reply == "y":
            text = get_message_text()

            if text is not None:
                if save_message(account, conversation, text):
                    refresh_conversation(account, conversation)

            return

        print("Please enter y or n.")


# =========================
# VIEW CONVERSATIONS
# =========================

def view_conversations(account, store):
    print("\n===== MY CONVERSATIONS =====")

    conversations = load_conversations(account)

    if conversations is None:
        return

    if not conversations:
        print("You have no conversations.")
        return

    for conversation in conversations.values():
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

        conversation = conversations.get(conversation_id)

        if (
            conversation is None
            or not is_participant(account, conversation)
        ):
            print("Conversation not found.")
            continue

        open_conversation(account, conversation)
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
