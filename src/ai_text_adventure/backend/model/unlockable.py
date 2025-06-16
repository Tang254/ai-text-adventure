from typing import List, Tuple, Union


class Unlockable:
    """
    Base for things that can be locked/unlocked (doors, elevators).
    """

    def __init__(self, id: str, description: str, locked: bool):
        self.id = id
        self.description = description
        self.locked = locked
        self.key_id = None

    def unlock(self, state) -> None:
        """Perform the unlock (flip flags, consume items, etc.)."""
        raise NotImplementedError


class Door(Unlockable):
    """
    A door (corridor) between two rooms.
    """

    def __init__(self, id: str, room_id: str, description: str, locked: bool = False, connects_to: str = None):
        super().__init__(id, description, locked)
        self.room_id = room_id
        self.connects_to = connects_to

    def unlock(self, state) -> None:
        if self.locked:
            self.locked = False
        elif not self.locked:
            print("This door is already unlocked.")


class ElevatorLink(Unlockable):
    """
    The elevator connection from one floor to the next.
    """

    def __init__(self, id: str, from_position: Tuple[Union[Tuple[int], int]], to_position: Tuple[Union[Tuple[int], int]], description: str, locked: bool = False):
        super().__init__(id, description, locked)
        self.from_pos = from_position
        self.to_pos = to_position

    def get_desstination(self, player_position: Tuple[Union[Tuple[int], int]]) -> Tuple[Union[Tuple[Union[Tuple[int], int]], str]]:
        assert player_position == self.from_pos or player_position == self.to_pos, "Elevator not reachable."
        return self.to_pos, "UP" if player_position == self.from_pos else self.to_pos, "DOWN"

    def unlock(self, state) -> None:
        if self.locked:
            self.locked = False
        elif not self.locked:
            print("This elevator is already unlocked.")
