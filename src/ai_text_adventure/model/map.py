from typing import List, Union, TYPE_CHECKING

from ai_text_adventure.utils.random_utils import load_json, visualize_map


class FloorMap:
    """
    A single floor’s layout (could be a grid or list of rooms -> list for now i guess?).
    """

    def __init__(self, level_number: int, floor_grid: List[List[object]], floor_description: str):
        self.level_number = level_number
        self.floor_grid = floor_grid  # room-IDs ?
        self.floor_description = floor_description

    # def get_room_at(self, position: List[int]) -> "Room":
    #    """Lookup the Room object at the given position."""
    #    pass

    def __str__(self) -> str:
        """
        Print the map in a grid-like display using the `id` attribute of each object,
        with fixed-width and fixed-height cells, and symbols to indicate doors, NPCs, and items.
        """
        return visualize_map(self.floor_grid)


class GameMap:
    """
    The entire complex: all floors + elevator links.
    """

    def __init__(self, map_file: str):
        self.map_file = map_file
        self.load_map(map_file)

    def load_map(self, map_file: str) -> None:
        """
        Load the map from a JSON file.
        """
        from ai_text_adventure.model.unlockable import ElevatorLink

        file = load_json(map_file, write=False)
        self.elevators = [ElevatorLink(elevator_dict["id"], elevator_dict["from_position"],
                                       elevator_dict["to_position"], elevator_dict["description"], elevator_dict["locked"])
                          for elevator_dict in file["elevators"]]

        # TODO: parse characters
        self.characters = [file]

        # TODO: parse items
        self.items = []

        self.floors = [FloorMap(map_dict["level"], self.parse_grid(map_dict), map_dict["description"])
                       for map_dict in file["floors"]]

    from ai_text_adventure.model.room import Room, Corridor
    from ai_text_adventure.model.unlockable import ElevatorLink

    def parse_grid(self, map_dict: dict) -> List[List[Union[Corridor, Room, ElevatorLink]]]:
        """
        Convert the grid of unlockable IDs into a grid of unlockable objects.
        """
        from ai_text_adventure.model.room import Room, Corridor

        grid, floor = map_dict["grid"], map_dict["level"]
        corridors, rooms, doors = map_dict["corridors"], map_dict["rooms"], self.parse_doors(
            map_dict["doors"])
        output_grid = []
        for i, row in enumerate(grid):
            output_row = []
            new_cell = None
            for j, cell in enumerate(row):
                description = ""
                if "c" in cell:
                    new_cell = Corridor(cell, [[i, j], floor], description)
                elif "r" in cell:
                    new_cell = Room(cell, [[i, j], floor], description)
                elif "e" in cell:
                    new_cell = next(
                        (elev for elev in self.elevators if elev.id == cell), None)

                if isinstance(new_cell, Corridor):
                    description = next(
                        (corridor["description"] for corridor in corridors if corridor["id"] == cell), None)
                elif isinstance(new_cell, Room):
                    description = next(
                        (room["description"] for room in rooms if room["id"] == cell), None)

                if description is None:
                    print("No description found for cell",
                          cell, "at position", (i, j))
                else:
                    new_cell.description = description

                if new_cell is not None:
                    new_cell_door = next(
                        (door for door in doors if door.room_id == new_cell.id), None)
                    if new_cell_door is not None:
                        new_cell.door = new_cell_door
                        print("added door to cell",
                              new_cell_door.id, "in", new_cell.id)
                    output_row.append(new_cell)
                else:
                    raise ValueError(
                        f"Unknown cell type: {cell} at position ({i}, {j})")

            output_grid.append(output_row)
        return output_grid

    from ai_text_adventure.model.unlockable import Door

    def parse_doors(self, doors: List[dict]) -> List[Door]:
        """
        Convert the list of door dictionaries into Door objects.
        """
        from ai_text_adventure.model.unlockable import Door
        output_doors = []
        for door in doors:
            door_obj = Door(
                id=door["id"],
                room_id=door["room_id"],
                description=door["description"],
                locked=door.get("locked", False),
            )
            output_doors.append(door_obj)
        return output_doors

    from ai_text_adventure.model.item import Item

    def parse_items(self, items: List[dict]) -> List[Item]:
        """
        Convert the list of item dictionaries into Item objects.
        """
        from ai_text_adventure.model.item import Item

        pass

    def get_by_id(self, id: str) -> Union[Room, Corridor, ElevatorLink, None]:
        """
        Get a room, corridor, or elevator link by its ID.
        """
        for floor in self.floors:
            for row in floor.floor_grid:
                for cell in row:
                    if cell.id == id:
                        return cell
        return None

    from ai_text_adventure.model.npc import NPC

    def parse_characters(self, characters: List[dict]) -> List[NPC]:
        """
        Convert the list of character dictionaries into NPC objects.
        """
        from ai_text_adventure.model.npc import NPC

        pass

    def randomly_place_npcs(self, npc_list: List[NPC]) -> None:
        """
        Scatter key & side NPCs across rooms each run for replayability.
        """
        pass


if __name__ == "__main__":
    map = GameMap("map.json")
    print(map.floors[0])

    player_pos = [[0, 2], 1]
    room = map.get_by_id("r1")
    room.init_player(player_pos)

    player_pos = [[0, 1], 1]
    room.enter(player_pos)
    room.exit(player_pos)
