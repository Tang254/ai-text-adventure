from typing import List, Tuple, Union, Optional


class Unlockable:
    """
    Base for things that can be locked/unlocked (doors, elevators).
    """

    def __init__(self, id: str, description: str, locked: bool, key_id: Optional[str]):
        self.id = id
        self.description = description
        self.locked = locked
        self.key_id = key_id

    def is_unlockable(self, state) -> bool:
        """
        Returns True if the object can be unlocked.
        """
        # If the object is not locked, it is unlockable
        # If its locked then check if the player has the key with key_id
        # In case of external conditions, this always return False
        return not self.locked or (self.key_id and state.player.inventory.has_item(self.key_id))
    
    def unlock(self, state, external_condition) -> str:

        object = self.__class__.__name__.lower()
        object = object.replace("link", "") if "link" in object else object


        if external_condition:
            self.locked = False
            print(f"the {object} is now unlocked.")
            return f"the {object} is now unlocked."


        if self.locked and self.key_id:
            if state.player.inventory.has_item(self.key_id):
                self.locked = False
                print(f"You have unlocked the {object} with {self.key_id}.")
                return f"You have unlocked the {object} with {self.key_id}."
            else:
                print(f"The {object} is locked. You don't have the key for it.")
                
        ## needs an external condition to unlock
        elif self.locked and not self.key_id:
            
            print(f"The {object} is locked. There must be a way to unlock it.")
            return f"The {object} is locked. There must be a way to unlock it."
        
        elif not self.locked:
            print(f"This {object} is unlocked.")
            return f"This {object} is unlocked."
        

class Door(Unlockable):
    """
    A door (corridor) between two rooms.
    """

    def __init__(self, id: str, room_id: str, description: str, locked: bool = False, connects_to: str = None, key_id: Optional[str] = None):
        super().__init__(id, description, locked, key_id)
        self.room_id = room_id
        self.connects_to = connects_to

    def unlock(self, state, external_condition = False) -> str:
        return super().unlock(state, external_condition)



class ElevatorLink(Unlockable):
    """
    The elevator connection from one floor to the next.
    """

    def __init__(self, id: str, from_position: Tuple[Union[Tuple[int], int]], to_position: Tuple[Union[Tuple[int], int]], description: str, locked: bool = False, key_id: Optional[str] = None):
        super().__init__(id, description, locked, key_id)
        self.from_pos = from_position
        self.to_pos = to_position

    def get_destination(self, player_position: Tuple[Union[Tuple[int], int]]) -> Tuple[Union[Tuple[Union[Tuple[int], int]], str]]:
        assert player_position == self.from_pos or player_position == self.to_pos, "Elevator not reachable."
        return self.to_pos, "UP" if player_position == self.from_pos else self.to_pos, "DOWN"

    def unlock(self, state, external_condition = False) -> None:
        return super().unlock(state, external_condition)
