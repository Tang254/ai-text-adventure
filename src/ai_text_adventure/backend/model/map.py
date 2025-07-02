from typing import List, Union, Tuple, TYPE_CHECKING
import random
from backend.utils.random_utils import load_json, visualize_map, visualize_map_blocks


class FloorMap:
    """
    A single floor’s layout (could be a grid or list of rooms -> list for now i guess?).
    """

    def __init__(self, level_number: int, floor_grid: List[List[object]], floor_description: str, side_npc_count: int):
        self.level_number = level_number
        self.floor_grid = floor_grid  # room-IDs ?
        self.floor_description = floor_description
        self.side_npc_count = side_npc_count

    # def get_room_at(self, position: List[int]) -> "Room":
    #    """Lookup the Room object at the given position."""
    #    pass

    def __str__(self) -> str:
        """
        Print the map in a grid-like display using the `id` attribute of each object,
        with fixed-width and fixed-height cells, and symbols to indicate doors, NPCs, and items.
        """
        return visualize_map(self.floor_grid, self.level_number)


class GameMap:
    """
    The entire complex: all floors + elevator links.
    """

    def __init__(self, map_file: str):
        self.map_file = map_file
        self.floors = []
        self.elevators = []
        self.npcs = []
        self.map_dict = self.load_map(map_file)
        self.visited = []  # Set to track visited cells

    def load_map(self, map_file: str) -> dict:
        """
        Load the map from a JSON file.
        """
        from backend.model.unlockable import ElevatorLink

        file = load_json(map_file, write=False)
        self.elevators = [ElevatorLink(elevator_dict["id"], (elevator_dict["from_position"]["coordinates"], int(elevator_dict["from_position"]["floor"])),
                                       (elevator_dict["to_position"]["coordinates"], int(elevator_dict["to_position"]["floor"])), elevator_dict["description"], elevator_dict["locked"])
                          for elevator_dict in file["elevators"]]

        self.floors = [FloorMap(map_dict["level"], self.parse_grid(map_dict), map_dict["description"], map_dict["side_npc_count"])
                       for map_dict in file["floors"]]

        return file

    def update_visited(self, player_position: Union[List[int], int]) -> None:
        """
        Update the visited set with the current player position.
        """
        if isinstance(player_position, list):
            player_position = tuple(player_position)

        if player_position not in self.visited and isinstance(player_position, tuple):
            self.visited.append(player_position)

    def is_valid_position(self, position: Union[List[int], int]) -> bool:
        """
        Check if the position is valid (within bounds of the map).
        """
        if isinstance(position, list):
            position = tuple(position)

        if not isinstance(position, tuple) or len(position) != 2 or len(position[0]) != 2 or not isinstance(position[1], int):
            return False

        floor_number = position[1] - 1
        if floor_number < 0 or floor_number >= len(self.floors):
            return False

        row, col = position[0]
        return 0 <= row < len(self.floors[floor_number].floor_grid) and 0 <= col < len(self.floors[floor_number].floor_grid[row])

    from backend.model.room import Room, Corridor
    from backend.model.unlockable import ElevatorLink

    def parse_grid(self, map_dict: dict) -> List[List[Union[Corridor, Room, ElevatorLink]]]:
        """
        Convert the grid of unlockable IDs into a grid of unlockable objects.
        """
        from backend.model.room import Room, Corridor
        from backend.model.item import load_items
        grid, floor = map_dict["grid"], map_dict["level"]
        corridors, rooms, doors, floor_side_npc_count = map_dict["corridors"], map_dict["rooms"], self.parse_doors(
            map_dict["doors"]), map_dict["side_npc_count"]

        items = load_items("items.json")

        output_grid = []
        for i, row in enumerate(grid):
            output_row = []
            new_cell = None
            for j, cell in enumerate(row):
                description = ""
                if "c" in cell:
                    """# Hole Metadaten (Beschreibung + Verbindungen) für diesen Korridor
                    corridor_meta = next(
                        (c for c in corridors if c["id"] == cell), None)

                    assert corridor_meta, f"Corridor {cell} not defined."
                    new_cell = Corridor(
                            cell,
                            [[i, j], floor],
                            corridor_meta.get("description", ""),
                            corridor_meta.get("leads_to", [])
                    )"""

                    leads_to = []
                    new_cell = Corridor(
                        cell, [[i, j], floor], description, leads_to)
                    description = next(
                        (corridor["description"] for corridor in corridors if corridor["id"] == cell), None)
                    leads_to = next(
                        (corridor["leads_to"] for corridor in corridors if corridor["id"] == cell), None)
                    cell_items = next(
                        (corridor["items"] for corridor in corridors if corridor["id"] == cell), [])
                    collected_items = []
                    for cell_item in cell_items:
                        for item_id, item in items.items():
                            if cell_item == item_id:
                                collected_items.append(item)
                    new_cell.add_items(collected_items)

                    assert description, f"Corridor {cell} not defined."
                    assert leads_to, f"Corridor {cell} connections not defined."
                    new_cell.description = description
                    new_cell.leads_to = leads_to

                elif "r" in cell:
                    new_cell = Room(cell, [[i, j], floor], description)
                    description = next(
                        (room["description"] for room in rooms if room["id"] == cell), None)
                    assert description, f"Room {cell} not defined."
                    new_cell.description = description

                    cell_items = next(
                        (room["items"] for room in rooms if room["id"] == cell), [])
                    collected_items = []
                    for cell_item in cell_items:
                        for item_id, item in items.items():
                            if cell_item == item_id:
                                collected_items.append(item)
                    new_cell.add_items(collected_items)

                elif "e" in cell:
                    new_cell = next(
                        (elev for elev in self.elevators if elev.id == cell), None)
                    assert new_cell, f"Elevator {cell} not defined."

                if new_cell.description == "":
                    print("No description found for cell",
                          cell, "at position", (i, j))

                if new_cell is not None:
                    new_cell_door = next(
                        (door for door in doors if door.room_id == new_cell.id), None)
                    if new_cell_door is not None:
                        new_cell.door = new_cell_door
                    output_row.append(new_cell)
                else:
                    raise ValueError(
                        f"Unknown cell type: {cell} at position ({i}, {j})")
            output_grid.append(output_row)

        return output_grid

    def get_rooms_at_floor(self, floor_number: int, locked: bool = None) -> List[Room]:
        from backend.model.room import Room

        return [room for rooms in self.floors[floor_number-1].floor_grid for room in rooms if isinstance(room, Room) and (room.door.locked == locked or locked == False)]

    def get_corridors_at_floor(self, floor_number: int) -> List[Corridor]:
        from backend.model.room import Corridor

        return [room for rooms in self.floors[floor_number-1].floor_grid for room in rooms if isinstance(room, Corridor)]

    def get_cell_at_position(self, player_position: Union[List[int], int]) -> Union[Corridor, Room, ElevatorLink]:
        # print(
        #     f"Current Cell: {self.floors[player_position[1] - 1].floor_grid[player_position[0][0]][player_position[0][1]].get_npcs()}")
        return self.floors[player_position[1]-1].floor_grid[player_position[0][0]][player_position[0][1]]

    def remove_room_by_pos(self, rooms: List[Union[Corridor, Room]], player_position: Union[List[int], int]) -> List[Union[Room, Corridor]]:
        """
        Filter the rooms and corridors at the player's position.
        """
        print(f"Removing room at position: {player_position}")
        return [room for room in rooms if hasattr(room, "position") and room.position != player_position]

    def random_init_player(self) -> Tuple[Union[Tuple[int], int]]:
        from backend.model.room import Room
        assert self.floors, "No floors available in the map."
        starting_room_dict = next(
            (room for room in self.map_dict.get(
                "special_rooms") if room["type"] == "starting_room"), None)

        assert starting_room_dict, "No starting room found in the map file."
        # Randomly select a floor and room
        print(f"STD: {starting_room_dict}")
        if starting_room_dict.get("id", None):
            locked_starting_cell = self.get_by_id(starting_room_dict["id"])
        else:
            locked_starting_cell = random.choice(
                self.get_rooms_at_floor(1, locked=False))

        if starting_room_dict.get("description", None):
            locked_starting_cell.description = starting_room_dict.get(
                "description")

        locked_starting_cell.init_player(locked_starting_cell.position)
        print(f"Pos: {locked_starting_cell.position}")
        self.update_visited(locked_starting_cell.position)
        return locked_starting_cell.position

    def randomly_place_npcs(self, player_position: Tuple[Union[Tuple[int], int]] = None) -> None:
        """
        Scatter key & side NPCs across rooms each run for replayability.
        """
        from backend.model.npc import NPC

        for floor in self.floors:

            floor_npcs = NPC.load_floor_npcs(
                "NPC.json", floor.level_number, floor.side_npc_count)

            floor_rooms = self.get_rooms_at_floor(floor.level_number, locked=False) if player_position is None else self.remove_room_by_pos(
                self.get_rooms_at_floor(floor.level_number, locked=False), player_position)

            floor_cells = self.get_corridors_at_floor(
                floor.level_number) + floor_rooms

            if floor_npcs:
                random.shuffle(floor_cells)
                sampled_cells = floor_cells[:len(floor_npcs)]
                assert len(sampled_cells) >= len(
                    floor_npcs), "Not enough cells to place NPCs."

                for i, npc in enumerate(floor_npcs):
                    # testing
                    if npc.id == "npc_annVire":
                        self.get_cell_at_position(
                            ([0, 0], 2)).add_npcs([npc])

                    # testing
                    elif npc.id == "npc_echo":
                        self.get_cell_at_position(
                            player_position).add_npcs([npc])
                    
                    else:
                        sampled_cells[i].add_npcs([npc])
                        print(f"Placed NPC {npc.id} at {sampled_cells[i].id} ")

                self.npcs.extend(floor_npcs)

    from backend.model.unlockable import Door

    def parse_doors(self, doors: List[dict]) -> List[Door]:
        """
        Convert the list of door dictionaries into Door objects.
        """
        from backend.model.unlockable import Door
        output_doors = []
        for door in doors:
            door_obj = Door(
                id=door["id"],
                room_id=door["room_id"],
                description=door["description"],
                locked=door.get("locked", False),
                connects_to=door.get("connects_to")
            )
            # print(door_obj.__dict__)
            output_doors.append(door_obj)
        return output_doors

    from backend.model.item import Item

    def parse_items(self, items: List[dict]) -> List[Item]:
        """
        Convert the list of item dictionaries into Item objects.
        """
        from backend.model.item import Item

        pass

    def get_by_id(self, id: str) -> Union[Room, Corridor, ElevatorLink, Door, None]:
        """
        Get a room, corridor, or elevator link by its ID.
        """
        for floor in self.floors:
            for row in floor.floor_grid:
                for cell in row:
                    if cell.id == id:
                        return cell

                    door = getattr(cell, "door", None)
                    if door and getattr(door, "id", None) == id:
                        return door

        return None

    def get_door(self, door_id: str) -> Door:
        from backend.model.room import Room
        for floor in self.floors:
            for row in floor.floor_grid:
                for cell in row:
                    if isinstance(cell, Room):
                        if cell.door.id == door_id:
                            return cell.door

        return None


if __name__ == "__main__":
    map = GameMap("map_og.json")

    pos = map.random_init_player()
    pos[1] = 1
    map.randomly_place_npcs(pos)

    positions = []
    import itertools
    for item in list(itertools.product([0, 1, 2], repeat=2)):
        positions.append((list(item), 1))

    print(visualize_map_blocks(map, pos, visited=positions))

    # player_pos = [[0, 2], 1]
    # room = map.get_by_id("r1")
    # room.init_player(player_pos)

    # player_pos = [[0, 1], 1]
    # room.enter(player_pos)
    # room.exit(player_pos)
