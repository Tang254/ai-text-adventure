from pathlib import Path # Importiert Path aus pathlib, um mit Dateipfaden plattformübergreifend zu arbeiten.
import json

# A global dictionary that stores all valid item combinations.
# Keys are sorted tuples of ingredient IDs, and values are result item data.
combination_rules = {}

def load_combinations(filename):
    """
    Loads combination rules from a JSON file and returns them as a dictionary.
    Each combination is mapped from a sorted tuple of ingredient IDs to a result item.
    """
    abs_path = Path(__file__).parent.parent / "resources" / filename
    with open(abs_path) as f:
        raw_data = json.load(f)

    return {
        tuple(sorted(entry["ingredients"])): entry["result"]
        for entry in raw_data
    }

# Load the combination rules "combinations.json"
combination_rules = load_combinations("combinations.json")


class Item:
    """
    Represents an item that can exist in the world, held by rooms or NPCs.
    Items may be combined or used as keys.
    """
    def __init__(
        self,
        id: str,
        name: str,
        description: str,
        movable: bool = True,
    ):
        self.id = id
        self.name = name
        self.description = description
        self.movable = movable
        self.holder = None  # The NPC or room currently holding the item

    # wandelt das Item in ein Dictionary um, um es z.B. zu speichern oder zu übertragen
    def to_dict(self) -> dict:
        """
        Converts the item into a dictionary, useful for saving or transmitting.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "movable": self.movable
        }

    # erstellt ein Item aus einem Dictionary (z.B. wenn die Daten aus einer Datei geladen werden)
    @classmethod
    def from_dict(cls, d: dict) -> "Item":
        """
        Creates an Item instance from a dictionary (e.g. when loading from a save file).
        """
        return cls(
            id=d["id"],
            name=d["name"],
            description=d["description"],
            movable=d.get("movable", True)
        )
    

    def __repr__(self):
        """
        Returns a string representation of the item for debugging purposes.
        """
        return f"Item(id={self.id}, name={self.name}, description={self.description})"


    def combine_with(self, other_item):
        """
        Attempts to combine this item with another item.
        If the combination exists in 'combination_rules', returns a new combined Item.
        Otherwise, returns None.
        """
        key = tuple(sorted([self.id, other_item.id]))

        if key in combination_rules:
            print("DEBUG: Kombination gefunden für:", key)
            data = combination_rules[key]
            return Item(
                id=data["id"],
                name=data["name"],
                description=data["description"]
            )
        else:
            return None



    from ai_text_adventure.model.unlockable import Unlockable
    def unlocks(self, unlockable: 'Unlockable') -> bool:
        """
        Return True if this item is the correct key for that Unlockable.
        """
        return getattr(unlockable, 'key_id', None) == self.id
    