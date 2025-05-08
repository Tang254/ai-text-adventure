from typing import List

from ai_text_adventure.model.unlockable import Unlockable
from ai_text_adventure.model.npc import NPC
from __main__ import combination_rules


class Item:
    """
    Items can be held by rooms or NPCs.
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
        self.holder: 'NPC' = None  # if NPC holds it; else in a room

    def combine_with(self, other: 'Item') -> 'Item':
        """
        Return a new Item if these two can be merged into something else.
        """
        # sorted to ensure the order of keys doesn't matter
        key = ",".join(sorted([self.id, other.id]))
        if key in combination_rules:
            rule = combination_rules[key]
            return Item(
                id=rule["id"],
                name=rule["name"],
                description=rule["description"]
            )
        return None


    def unlocks(self, unlockable: 'Unlockable') -> bool:
        """
        Return True if this item is the correct key for that Unlockable.
        """
        return getattr(unlockable, 'key_id', None) == self.id