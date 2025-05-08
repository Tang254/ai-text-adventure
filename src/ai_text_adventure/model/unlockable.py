from typing import List, Union, TYPE_CHECKING

if TYPE_CHECKING:
    from ai_text_adventure.core.gamestate import GameState


class Unlockable:
    """
    Base for things that can be locked/unlocked (doors, elevators).
    """
    

    def __init__(self, id: str, description: str, locked: bool = True):
        self.id = id
        self.description = description
        self.locked = locked
    
    def check_if_unlockable(self, state: 'GameState') -> bool:
        """
        Hard‐coded logic to decide if this can now be unlocked.
        """
        raise NotImplementedError

    def unlock(self, state: 'GameState') -> None:
        """Perform the unlock (flip flags, consume items, etc.)."""
        raise NotImplementedError


class Door(Unlockable):
    """
    A door (corridor) between two rooms.
    """
    
    def __init__(self, id: str, room_id: str, description: str, locked: bool = True):
        super().__init__(id, description, locked)
        self.room_id = room_id

    def check_if_unlockable(self, state: 'GameState') -> bool:
        # TODO: e.g. state.player.inventory.has_item(self.id + "_key")
        return False

    def unlock(self, state: 'GameState') -> None:
        if self.check_if_unlockable(state):
            self.locked = False
        else:
            print("Cannot unlock this door.")


class ElevatorLink(Unlockable):
    """
    The elevator connection from one floor to the next.
    """
    def __init__(self, id: str, from_position: List[Union[List[int], int]], to_position: List[Union[List[int], int]], description: str, locked: bool = True):
        super().__init__(id, description, locked)
        self.from_pos = from_position
        self.to_pos = to_position

    def check_if_unlockable(self, state: 'GameState') -> bool:
        # TODO: implement master‐key fragment check
        return False

    def unlock(self, state: 'GameState') -> None:
        self.locked = False

    def move_to_floor(self, state: 'GameState') -> None:
        """
        Actually move the player if unlocked.
        """
        if not self.locked:
            # TODO: update state.player.position
            pass