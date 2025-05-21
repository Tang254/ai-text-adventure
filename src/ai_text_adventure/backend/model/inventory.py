from typing import List, Optional
from pathlib import Path
from ai_text_adventure.backend.model.item import Item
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
    with open(abs_path) as f:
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

