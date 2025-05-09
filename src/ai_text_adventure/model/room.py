from typing import List, TYPE_CHECKING, Union

    

class Cell:

    def __init__(
        self,
        id: str,
        position: List[Union[List[int], int]],
        description: str,
    ):
        self.id = id
        self.position = position 
        self.description = description
        
        self._items = []
        self._npcs = []
        self._unlockables = []

    # from ai_text_adventure.model.item import Item
    # def add_items(self, items: List['Item']) -> None:
    #     """
    #     Add items to the corridor.
    #     """
    #     self._items.extend(items)

    # def get_item_by_id(self, item_id: str) -> Union['Item', None]:
    #     """
    #     Get an item by its ID.
        
    #     Args:
    #         item_id (str): The ID of the object to search for.
        
    #     Returns:
    #         Union['Item', None]: The item if found, otherwise None.
    #     """
    #     for item in self._items:
    #         if item.id == item_id:
    #             return item
    #     return None
    
    # from ai_text_adventure.model.npc import NPC
    # def add_npcs(self, npcs: List['NPC']) -> None:
    #     """
    #     Add NPCs to the corridor.
    #     """
    #     self._npcs.extend(npcs)

    # def get_npc_by_id(self, npc_id: str) -> Union['NPC', None]:
    #     """
    #     Get an npc by its ID.
        
    #     Args:
    #         npc_id (str): The ID of the npc to search for.
        
    #     Returns:
    #         Union['NPC', None]: The npc if found, otherwise None.
    #     """
    #     for npc in self._npcs:
    #         if npc.id == npc_id:
    #             return npc
    #     return None

    # from ai_text_adventure.model.unlockable import Unlockable

    # def add_unlockables(self, unlockables: List['Unlockable']) -> None: 
    #     """
    #     Add unlockables to the corridor.
    #     """
    #     self._unlockables.extend(unlockables)

    # def get_unlockable_by_id(self, unlockable_id: str) -> Union['Unlockable', None]:
    #     """
    #     Get an unlockable by its ID.
        
    #     Args:
    #         unlockable_id (str): The ID of the unlockable to search for.
        
    #     Returns:
    #         Union['Unlockable', None]: The unlockable if found, otherwise None.
    #     """
    #     for unlockable in self._unlockables:
    #         if unlockable.id == unlockable_id:
    #             return unlockable
    #     return None
                    
    
    
class Room(Cell):
    """
    A single room: holds items, NPCs, and unlockables.
    """
    def __init__(
        self,
        id: str,
        position: List[Union[List[int], int]],
        description: str,
    ):
        super().__init__(id, position, description)
        self._door = None
        self._player_in_room = False
    
    from ai_text_adventure.model.unlockable import Door

    @property
    def door(self) -> Door:
        return self._door

    @door.setter
    def door(self, value: Door) -> None:
        self._door = value
    

    def check_if_player_in_room(self, player_position: List[Union[List[int], int]]) -> bool:
        """
        check if player in room.
        
        Args:
            player_position (List[Union[List[int], int]]): The position of the player in the floor, floor number.
        
        Returns:
            bool: The player in room true, else false.
        """
        return self._player_in_room and player_position == self.position
        
    
    def init_player(self) -> None:
        """
        Initialize the player inside this room.
        """
        self._player_in_room = True

    def enter(self, player_position: List[Union[List[int], int]]) -> None:
        """Logic when the player enters this room.
        args:
            player_position (List[Union[List[int], int]]): The position of the player in the floor, floor number.
        """
        if self.door is not None and not self.door.locked and player_position == self.position:
            print(f"You enter the room {self.id}.")
            self._player_in_room = True
        elif player_position != self.position:
            print(f"You are not at the door to {self.id}.")
        elif self.door.locked:
            print(f"The door to {self.id} is locked.")

    def exit(self, player_position: List[Union[List[int], int]]) -> None:
        """Logic when the player leaves this room."""
        if self._player_in_room and player_position == self.position:
            self._player_in_room = False
            print(f"You leave the room {self.id}.")
        else:
            print(f"You are not in the room {self.id}.")


class Corridor(Cell):
    """
    A single corridor: holds items, NPCs, and unlockables.
    """
    def __init__(
        self,
        id: str,
        position: List[Union[List[int], int]],
        description: str,

    ):
        super().__init__(id, position, description)
