from typing import List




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
        
    def combine_with(self, other: 'Item') -> 'Item':
        """
        Return a new Item if these two can be merged into something else.
        """
        pass
    
    from ai_text_adventure.model.unlockable import Unlockable
    def unlocks(self, unlockable: Unlockable) -> bool:
        """
        Return True if this item is the correct key for that Unlockable.
        """
        return False