from typing import List

from ai_text_adventure.model.unlockable import Unlockable
from ai_text_adventure.model.npc import NPC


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
        pass

    def unlocks(self, unlockable: 'Unlockable') -> bool:
        """
        Return True if this item is the correct key for that Unlockable.
        """
        return False