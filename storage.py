
"""Temporary in-memory data. PostgreSQL will replace this later."""


class MarketplaceStore:
    def __init__(self):
        self.accounts = {}
        self.listings = {}
        self.orders = {}
        self.next_listing_id = 1
        self.next_order_id = 1
