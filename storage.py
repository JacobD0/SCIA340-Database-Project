
"""Temporary in-memory storage for the marketplace."""


class MarketplaceStore:
    def __init__(self):
        self.accounts = {}
        self.listings = {}
        self.orders = {}
        self.conversations = {}
        self.reviews = {}
        self.support_cases = {}
        self.audit_events = []
        self.profiles = {}
        self.order_menu_ids = {}

        self.next_order_menu_id = 1
        self.next_listing_id = 1
        self.next_order_id = 1
        self.next_conversation_id = 1
        self.next_message_id = 1
        self.next_review_id = 1
        self.next_case_id = 1
        self.next_profile_id = 1