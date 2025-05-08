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
        if item not in self.items:
            self.items.append(item)


    def remove_item(self, item: Item) -> None:
        """Remove an item from the inventory."""
        if item in self.items:
            self.items.remove(item)


    def has_item(self, item_id: str) -> bool:
        """Check if an item with this ID exists."""
        return any(item.id == item_id for item in self.items)
        

    def list_items(self) -> List[Item]:
        """Return the current list of items."""
        return self.items