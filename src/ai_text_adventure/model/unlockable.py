from typing import List, Union



class Unlockable:
    """
    Base for things that can be locked/unlocked (doors, elevators).
    """
    

    def __init__(self, id: str, description: str, locked: bool):
        self.id = id
        self.description = description
        self.locked = locked
        self.key_id = None

    def unlock(self) -> None:
        """Perform the unlock (flip flags, consume items, etc.)."""
        raise NotImplementedError


class Door(Unlockable):
    """
    A door (corridor) between two rooms.
    """
    
    def __init__(self, id: str, room_id: str, description: str, locked: bool = False):
        super().__init__(id, description, locked)
        self.room_id = room_id


    def unlock(self) -> None:
        if self.locked:
            self.locked = False
        elif not self.locked:
            print("This door is already unlocked.")


class ElevatorLink(Unlockable):
    """
    The elevator connection from one floor to the next.
    """
    def __init__(self, id: str, from_position: List[Union[List[int], int]], to_position: List[Union[List[int], int]], description: str, locked: bool = False):
        super().__init__(id, description, locked)
        self.from_pos = from_position
        self.to_pos = to_position

    def unlock(self) -> None:
        if self.locked:
            self.locked = False
        elif not self.locked:
            print("This door is already unlocked.")

        
