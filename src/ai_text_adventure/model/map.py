from typing import List
from ai_text_adventure.model.room import Room
from ai_text_adventure.model.unlockable import ElevatorLink

class FloorMap:
    """
    A single floor’s layout (could be a grid or list of rooms -> list for now i guess?).
    """
    def __init__(self, level_number: int, floor_grid: List[List[object]]):
        self.level_number = level_number
        self.floor_grid = floor_grid  # room-IDs ?

    #ef get_room_at(self, position: List[int]) -> "Room":
    #    """Lookup the Room object at the given position."""
    #    pass


class GameMap:
    """
    The entire complex: all floors + elevator links.
    """
    def __init__(self, floors: List[FloorMap], elevators: List["ElevatorLink"]):
        self.floors = floors
        self.elevators = elevators

    def randomly_place_npcs(self, npc_list: List["Room"]) -> None:
        """
        Scatter key & side NPCs across rooms each run for replayability.
        """
        pass