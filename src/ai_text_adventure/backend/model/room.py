from typing import Tuple, List, TYPE_CHECKING, Union


class ItemNotFound(Exception):
    pass


class ItemNotMovable(Exception):
    pass


class Cell:

    def __init__(
        self,
        id: str,
        position: Tuple[Union[Tuple[int], int]],
        description: str,
    ):
        self.id = id
        self.position = position
        self.description = description

        self._items = []
        self._npcs = []
        self._unlockables = []

    def accessible_from_position(self, player_position: Tuple[Union[Tuple[int], int]]) -> bool:
        """
        Check if the player can access this room from their current position.

        Args:
            player_position (Tuple[Union[Tuple[int], int]]): The position of the player in the floor, floor number.

        Returns:
            bool: True if the player can access the room, else False.
        """
        return player_position == self.position

    from backend.model.item import Item

    def add_items(self, items: List[Item]) -> None:
        """
        Add items to the corridor.
        """
        if items != []:
            self._items.extend(items)

    def remove_items(self, items: List[Item]) -> None:
        """
        Remove items from the corridor.
        """
        for item in items:
            if item in self._items:
                self._items.remove(item)

    def take_item(self, item_id: str) -> Tuple[str, Union[Item, None]]:
        """
        Add items to the corridor.
        """
        item = self.get_item_by_id(item_id)
        if item and item.movable:
            self.remove_items([item])
            return item, f"You took {item.name} and added it to your inventory."
        elif item and item.movable is False:
            return None, f"You can't move {item.name}."
        else:
            return None, f"You looked around you couldn't find such an item."

    def get_item_by_id(self, item_id: str) -> Union[Item, None]:
        """
        Get an item by its ID.

        Args:
            item_id (str): The ID of the object to search for.

        Returns:
            Union['Item', None]: The item if found, otherwise None.
        """
        for item in self._items:
            if item.id == item_id:
                return item
        return None

    from backend.model.npc import NPC

    def add_npcs(self, npcs: List[NPC]) -> None:
        """
        Add NPCs to the corridor.
        """
        self._npcs.extend(npcs)

    def get_npc_by_id(self, npc_id: str) -> Union[NPC, None]:
        """
        Get an npc by its ID.

        Args:
            npc_id (str): The ID of the npc to search for.

        Returns:
            Union['NPC', None]: The npc if found, otherwise None.
        """
        for npc in self._npcs:
            if npc.id == npc_id:
                return npc
        return None

    def get_npcs(self) -> List[NPC]:
        """
        Get all NPCs in the corridor.

        Returns:
            List[NPC]: A list of NPCs in the corridor.
        """
        return self._npcs

    # from backend.model.unlockable import Unlockable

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
        position: Tuple[Union[Tuple[int], int]],
        description: str,
    ):
        super().__init__(id, position, description)
        self._door = None
        self._player_in_room = False

    from backend.model.unlockable import Door

    @property
    def door(self) -> Door:
        return self._door

    @door.setter
    def door(self, value: Door) -> None:
        self._door = value

    def check_if_player_in_room(self, player_position: Tuple[Union[Tuple[int], int]]) -> bool:
        """
        check if player in room.

        Args:
            player_position (Tuple[Union[Tuple[int], int]]): The position of the player in the floor, floor number.

        Returns:
            bool: The player in room true, else false.
        """
        self.validate_position(player_position)
        return self._player_in_room

    def validate_position(self, player_position: Tuple[Union[Tuple[int], int]]) -> None:
        """
        Validate the player position.

        Args:
            player_position (Tuple[Union[Tuple[int], int]]): The position of the player in the floor, floor number.

        """
        if self._player_in_room and not super().accessible_from_position(player_position):
            raise AssertionError("Map position and InRoom position  mismatch.")

    def init_player(self, player_position: Tuple[Union[Tuple[int], int]]) -> None:
        """
        Initialize the player inside this room.
        """
        if super().accessible_from_position(player_position):
            self._player_in_room = True
        else:
            raise AssertionError("Room not Accessible.")

    def enter(self, player_position: Tuple[Union[Tuple[int], int]]) -> None:
        """Logic when the player enters this room.
        args:
            player_position (Tuple[Union[Tuple[int], int]]): The position of the player in the floor, floor number.
        """
        self.validate_position(player_position)
        if self._player_in_room:
            print(f"You are already in the room {self.id}.")
        elif getattr(self.door, "locked", None) == False and super().accessible_from_position(player_position):
            print(f"You enter the room {self.id}.")
            self._player_in_room = True
        elif getattr(self.door, "locked", None) and super().accessible_from_position(player_position):
            print(f"The door to {self.id} is locked.")
        else:
            print(f"You are not at the door to {self.id}.")

    def exit(self, player_position: Tuple[Union[Tuple[int], int]]) -> None:
        """Logic when the player leaves this room."""
        self.validate_position(player_position)
        if self._player_in_room and getattr(self.door, "locked", None) == False:
            self._player_in_room = False
            print(f"You leave the room {self.id}.")

        elif self._player_in_room and getattr(self.door, "locked", None):
            print(f"You can't leave the room.")
        else:
            print(f"You are not in the room {self.id}.")


class Corridor(Cell):
    """
    A single corridor: holds items, NPCs, and unlockables.
    """

    def __init__(
        self,
        id: str,
        position: Tuple[Union[Tuple[int], int]],
        description: str,
        leads_to=None
    ):
        if leads_to is None:
            leads_to = []
        self.leads_to = leads_to
        super().__init__(id, position, description)
