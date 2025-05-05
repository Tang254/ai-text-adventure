from typing import List
from ai_text_adventure.model.item import Item

class Inventory:
    """
    Container for Item instances held by a Player or NPC.
    """
    def __init__(self):
        self.items: List[Item] = []

    def add_item(self, item: Item) -> None:
        """Add an item to the inventory."""
        pass

    def remove_item(self, item: Item) -> None:
        """Remove an item from the inventory."""
        pass

    def has_item(self, item_id: str) -> bool:
        """Check if an item with this ID exists."""
        pass

    def list_items(self) -> List[Item]:
        """Return the current list of items."""
        return self.items