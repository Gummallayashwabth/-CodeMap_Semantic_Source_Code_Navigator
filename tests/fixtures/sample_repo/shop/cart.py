from .db import create_connection, save_order
from .validation import validate_input


class Cart:
    """Shopping cart holding line items."""

    def __init__(self):
        self.items = []

    def add_item(self, payload):
        """Add an item after validating the payload."""
        validate_input(payload)
        self.items.append(payload)

    def checkout(self, db_path):
        """Compute the total and store the order."""
        conn = create_connection(db_path)
        save_order(conn, self)
