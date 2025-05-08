from typing import List, TYPE_CHECKING, Union

if TYPE_CHECKING:
    from ai_text_adventure.model.item import Item
    from ai_text_adventure.model.npc import NPC
    from ai_text_adventure.model.unlockable import Unlockable, Door


    
class Room:
    """
    A single room: holds items, NPCs, and unlockables.
    """
    def __init__(
        self,
        id: str,
        position: List[Union[List[int], int]],
        description: str,
    ):
        self.id = id
        self.position = position 
        self._door = None
        self.description = description
        
        self._items = []
        self._npcs = []
        self._unlockables = []
        self._has_player = False
        
    @property
    def door(self) -> 'Door':
        return self._door

    @door.setter
    def door(self, value: 'Door') -> None:
        self._door = value
    
    def add_items(self, items: List['Item']) -> None:
        """
        Add items to the corridor.
        """
        self._items.extend(items)

    def add_npcs(self, npcs: List['NPC']) -> None:
        """
        Add NPCs to the corridor.
        """
        self._npcs.extend(npcs)

    def add_unlockables(self, unlockables: List['Unlockable']) -> None: 
        """
        Add unlockables to the corridor.
        """
        self._unlockables.extend(unlockables)

    def get_by_id(self, item_id: str, item_type: str, player_position: List[Union[List[int], int]]) -> Union['Item', 'Unlockable', 'NPC', None]:
        """
        Get an object by its ID and type.
        
        Args:
            item_id (str): The ID of the object to search for.
            item_type (str): The type of object to search for. Can be "item", "unlockable", or "npc".
            player_position (List[Union[List[int], int]]): The position of the player in the floor, floor number.
        
        Returns:
            Union['Item', 'Unlockable', 'NPC', None]: The object if found, otherwise None.
        """
        if self._has_player and player_position == self.position:
            if item_type.lower() == "item":
                for item in self._items:
                    if item.id == item_id:
                        return item
            elif item_type.lower() == "unlockable":
                for unlockable in self._unlockables:
                    if unlockable.id == item_id:
                        return unlockable
            elif item_type.lower() == "npc":
                for npc in self._npcs:
                    if npc.id == item_id:
                        return npc
            else:
                raise ValueError(f"Invalid item_type: {item_type}. Must be 'item', 'unlockable', or 'npc'.")
        else:
            print(f"You are not in the room {self.id}.")
        return None
    
    def init_player(self) -> None:
        """
        Initialize the player in this room.
        """
        self._has_player = True

    def enter(self, player_position: List[Union[List[int], int]]) -> None:
        """Logic when the player enters this room.
            
        args:
            player_position (List[Union[List[int], int]]): The position of the player in the floor, floor number.
        """
        if self.door is not None and not self.door.locked and player_position == self.position:
            print(f"You enter the room {self.id}.")
            self._has_player = True
        elif player_position != self.position:
            print(f"You are not at the door to {self.id}.")
        elif self.door.locked:
            print(f"The door to {self.id} is locked.")

    def exit(self, player_position: List[Union[List[int], int]]) -> None:
        """Logic when the player leaves this room."""
        if self._has_player and player_position == self.position:
            self._has_player = False
            print(f"You leave the room {self.id}.")
        else:
            print(f"You are not in the room {self.id}.")


class Corridor:
    """
    A single corridor: holds items, NPCs, and unlockables.
    """
    def __init__(
        self,
        id: str,
        position: List[Union[List[int], int]],
        description: str,

    ):
        self.id = id
        self.position = position 
        self.description = description

        self.items = []
        self.npcs = []
        self.unlockables = []

    def add_items(self, items: List['Item']) -> None:
        """
        Add items to the corridor.
        """
        self.items.extend(items)

    def add_npcs(self, npcs: List['NPC']) -> None:
        """
        Add NPCs to the corridor.
        """
        self.npcs.extend(npcs)

    def add_unlockables(self, unlockables: List['Unlockable']) -> None: 
        """
        Add unlockables to the corridor.
        """
        self.unlockables.extend(unlockables)

    def get_by_id(self, item_id: str, item_type: str, player_position: List[Union[List[int], int]]) -> Union['Item', 'Unlockable', 'NPC', None]:
        """
        Get an object by its ID and type.
        
        Args:
            item_id (str): The ID of the object to search for.
            item_type (str): The type of object to search for. Can be "item", "unlockable", or "npc".
            player_position (List[Union[List[int], int]]): The position of the player in the floor, floor number.
        
        Returns:
            Union['Item', 'Unlockable', 'NPC', None]: The object if found, otherwise None.
        """
        if player_position == self.position:
            if item_type.lower() == "item":
                for item in self.items:
                    if item.id == item_id:
                        return item
            elif item_type.lower() == "unlockable":
                for unlockable in self.unlockables:
                    if unlockable.id == item_id:
                        return unlockable
            elif item_type.lower() == "npc":
                for npc in self.npcs:
                    if npc.id == item_id:
                        return npc
            else:
                raise ValueError(f"Invalid item_type: {item_type}. Must be 'item', 'unlockable', or 'npc'.")
        else:
            print(f"You are not in the room {self.id}.")
        return None