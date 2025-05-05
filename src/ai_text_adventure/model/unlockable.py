from ai_text_adventure.core.gamestate import GameState
from ai_text_adventure.model.room import Room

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
    def __init__(self, id: str, room_a: 'Room', room_b: 'Room', locked: bool = True):
        super().__init__(id, f"Door between {room_a.id} and {room_b.id}", locked)
        self.room_a = room_a
        self.room_b = room_b

    def check_if_unlockable(self, state: 'GameState') -> bool:
        # TODO: e.g. state.player.inventory.has_item(self.id + "_key")
        return False

    def unlock(self, state: 'GameState') -> None:
        self.locked = False


class ElevatorLink(Unlockable):
    """
    The elevator connection from one floor to the next.
    """
    def __init__(self, id: str, from_room: 'Room', to_room: 'Room', locked: bool = True):
        super().__init__(id, f"Elevator from {from_room.id} to {to_room.id}", locked)
        self.from_room = from_room
        self.to_room = to_room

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