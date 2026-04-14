# Importiert Path aus pathlib, um mit Dateipfaden plattformübergreifend zu arbeiten.
from pathlib import Path
import json

# A global dictionary that stores all valid item combinations.
# Keys are sorted tuples of ingredient IDs, and values are result item data.
items = {}                   # id -> Item-Object

# Items are loaded into a global dictionary because they are core objects used throughout


def load_items(filename: str) -> None:
    """
    Lädt Item-Definitionen aus JSON-Datei
    """
    abs_path = Path(__file__).parent.parent / "resources" / filename
    with open(abs_path, "r", encoding="utf-8") as f:
        raw_items = json.load(f)

    global items
    items = {
        # Convert each dict to an Item and index by its ID
        item["id"]: Item.from_dict(item)
        for item in raw_items
    }
    return items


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
        # (x, y) coordinates in the room
        position: tuple = None,
        # Whether the item is currently activated (e.g., a power box)
        activated: bool = None,
        args: dict = None,
        items: list = None
    ):
        self.id = id
        self.name = name
        self.description = description
        self.movable = movable
        self.position = position
        self.activated = activated
        self.args = args
        # The NPC or room currently holding the item
        self.holder = None
        self.items = items if items is not None else []

    def __str__(self):
        """
        Returns a string representation of the item.
        """
        return f"Item(id={self.id}, name={self.name}, description={self.description}, movable={self.movable}, position={self.position}, activated={self.activated})"
    # Converts the item into a dictionary, useful for saving or transmitting

    def to_dict(self) -> dict:
        """
        Converts the item into a dictionary, useful for saving or transmitting.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "movable": self.movable,
            "position": self.position,
            "activated": self.activated,
            "args": self.args,
            "items": [item.to_dict() for item in self.items] if self.items else []
        }

    # Creates an Item from a dictionary (e.g., when loading from a file)
    @classmethod
    def from_dict(cls, d: dict) -> "Item":
        """
        Creates an Item instance from a dictionary (e.g. when loading from a save file).
        """
        return cls(
            id=d["id"],
            name=d["name"],
            description=d["description"],
            movable=d.get("movable", True),
            position=tuple(d["position"]) if "position" in d else None,
            activated=d.get("activated", None),
            args=d.get("args", None),
            items=[cls.from_dict(item) for item in d.get("items", [])]
        )

    from backend.model.unlockable import Unlockable

    def unlocks(self, unlockable: 'Unlockable') -> bool:
        """
        Return True if this item is the correct key for that Unlockable.
        """
        return getattr(unlockable, 'key_id', None) == self.id

    def use_lever(self, state):
        # Only for lever
        if not "lever" in str(self.id):
            return "This is not a lever!"

        target_id = self.args.get("target_item_id")
        if target_id:
            box = state.items.get(target_id)
            if box and not getattr(box, "activated", False):
                box.activated = True
                return "You pull the lever. You hear a distant click as the power box hums to life."
            elif box and getattr(box, "activated", False):
                return "The power box is already activated."


def get_item(id: str) -> Item:
    return items.get(id, None)


# Load the item definitions from "items.json"
load_items("items.json")
