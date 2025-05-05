from typing import List
from ai_text_adventure.model.item import Item
from ai_text_adventure.model.npc import NPC
from ai_text_adventure.model.unlockable import Unlockable

class Room:
    """
    A single room: holds items, NPCs, and unlockable connections.
    """
    def __init__(
        self,
        id: str,
        items: List['Item'],
        npcs: List['NPC'],
        unlockables: List['Unlockable'],
        position: List[int],
    ):
        self.id = id
        self.items = items
        self.npcs = npcs
        self.unlockables = unlockables
        self.position = position  # e.g. [floor_index, x, y] didnt decide yet

    def enter(self) -> None:
        """Logic when the player enters this room."""
        pass

    def exit(self) -> None:
        """Logic when the player leaves this room."""
        pass