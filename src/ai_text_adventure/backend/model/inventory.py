from typing import List
from backend.model.item import Item
import json


class Inventory:
    """
    Container for Item instances held by a Player or NPC.
    """

    def __init__(self):
        self.items = []

    def add_item(self, item: Item) -> None:
        """Add an item to the inventory."""
        if not isinstance(item, Item):
            raise TypeError(
                "Only Item instances can be added to the inventory.")
        if not self.has_item(item.id):
            # Check if the item is already in the inventory
            self.items.append(item)
    def add_item_from_dict(self, item_dict: dict) -> None:
        """
        Create an Item from a dictionary and add it to the inventory.
    
        Parameters:
        item_dict (dict): Dictionary containing item data with at least 'id' and 'name' keys
        """
        if not isinstance(item_dict, dict):
            raise TypeError("Item data must be a dictionary")
    
        # Create an Item instance from the dictionary
        item = Item.from_dict(item_dict)
    
        # Add the item to the inventory
        self.add_item(item)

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

    def to_json(self) -> str:
        """Serialize the inventory as a JSON string."""
        items_data = [item.to_dict() for item in self.items]
        return json.dumps({"items": items_data})

    @classmethod
    def from_json(cls, json_str: str) -> "Inventory":
        """Create an Inventory instance from a JSON-string."""
        data = json.loads(json_str)
        inventory = cls()
        for item_data in data["items"]:
            inventory.add_item(Item.from_dict(item_data))
        return inventory
