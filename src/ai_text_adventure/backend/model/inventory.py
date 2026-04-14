from typing import List, Optional
from pathlib import Path
from backend.model.item import Item, items
import json

combination_rules = {}  # (id1, id2,...) -> result_item_data

# Combinations are loaded and returned as plain data structures since they are rule-based, stateless
# only needed locally where crafting logic is applied


def load_combinations(filename):
    """
    Loads combination rules from a JSON file and returns them as a dictionary.
    Maps a sorted tuple of ingredient IDs to the resulting item ID.
    """
    abs_path = Path(__file__).parent.parent / "resources" / filename
    with open(abs_path, "r", encoding="utf-8") as f:
        return {
            # Use sorted tuple of ingredients as key
            tuple(sorted(entry["ingredients"])): entry["result"]
            for entry in json.load(f)
        }


# Load the combination rules "combinations.json"
combination_rules = load_combinations("combinations.json")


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

    def add_item_from_dict(self, item_data: dict) -> None:
        """
        Create an Item from a dictionary or item ID and add it to the inventory.

        Parameters:
        item_data (dict or str): Either a dictionary containing item data or an item ID string
        """
        if isinstance(item_data, str):
            # If item_data is a string, treat it as an item ID
            if item_data not in items:
                raise ValueError(f"No item found with ID: {item_data}")
            item = items[item_data]
        else:
            # If item_data is a dictionary, create a new Item instance
            if not isinstance(item_data, dict):
                raise TypeError("Item data must be a dictionary or string ID")
            item = Item.from_dict(item_data)

        # Add the item to the inventory
        self.add_item(item)

    def select_by_id(self, item_id: str) -> Optional[Item]:
        """
        Select an item by its ID from the inventory.
        Returns the Item if found, otherwise None.
        """
        for item in self.items:
            if item.id == item_id:
                return item
        return None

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

    # Accepts any number of Item objects as arguments (*args), returns an Item or None
    def combine_items(self, *items: Item) -> Optional[Item]:
        """
        Attempts to combine this item with another item.
        If the combination exists in 'combination_rules', returns a new combined Item.
        Otherwise, returns None.
        """
        ingredient_ids = tuple(sorted(item.id for item in items))

        # Walrus operator (:=): assigns result_data only if the key is found in the combination_rules dict.
        if result_data := combination_rules.get(ingredient_ids):
            # Create a new Item instance for the result
            return Item(
                id=result_data["id"],
                name=result_data["name"],
                description=result_data["description"],
                movable=result_data.get("movable", True)
            )
        return None

    def __str__(self):
        return "\n".join([f"{item.name} [id: {item.id}]: {item.description}" for item in self.items])
