import json

"""
json_validation.py

This module provides a utility function to validate the structure and consistency of a JSON map file 
used in the AI Text Adventure game. The validation ensures that all referenced IDs (e.g., rooms, 
corridors, elevators) exist, and that coordinates and floor references are within valid bounds.

Validation checks include (subject to update):
- Ensuring all room and corridor IDs referenced in the grid exist in the respective sections.
- Verifying that door `room_id` references correspond to existing rooms.
- Checking that elevator `from_position` and `to_position` coordinates are within the grid bounds 
  and that the referenced floor levels exist.

Raises:
- ValueError: If any validation check fails, an appropriate error message is provided.

Usage:
- Call `validate_map(json_file_path)` with the path to the JSON file to perform validation.
"""


def validate_map(json_file_path):
    """
    Validates the JSON map file for consistency and correctness.

    Args:
        json_file_path (str): Path to the JSON file.

    Raises:
        ValueError: If any validation check fails.
    """
    with open(json_file_path, 'r') as file:
        data = json.load(file)

    floors = {floor["level"]: floor for floor in data["floors"]}
    elevator_ids = {elevator["id"] for elevator in data["elevators"]}

    for floor in data["floors"]:
        grid = floor["grid"]
        grid_rows = len(grid)
        grid_cols = len(grid[0]) if grid else 0

        # Validate rooms and corridors in the grid
        room_ids = {room["id"] for room in floor["rooms"]}
        corridor_ids = {corridor["id"] for corridor in floor["corridors"]}

        for row in grid:
            for cell in row:
                if cell.startswith("r") and cell not in room_ids:
                    raise ValueError(
                        f"Room ID '{cell}' in grid does not exist in rooms on floor {floor['level']}.")
                if cell.startswith("c") and cell not in corridor_ids:
                    raise ValueError(
                        f"Corridor ID '{cell}' in grid does not exist in corridors on floor {floor['level']}.")

        # Validate doors
        for door in floor["doors"]:
            if door["room_id"] not in room_ids:
                raise ValueError(
                    f"Door ID '{door['id']}' references non-existent room ID '{door['room_id']}' on floor {floor['level']}.")

    # Validate elevators
    for elevator in data["elevators"]:
        from_position = elevator["from_position"]
        to_position = elevator["to_position"]

        for position, label in [(from_position, "from_position"), (to_position, "to_position")]:
            floor_level = position["floor"]
            coordinates = position["coordinates"]

            if floor_level not in floors:
                raise ValueError(
                    f"Elevator '{elevator['id']}' references non-existent floor '{floor_level}' in {label}.")

            grid = floors[floor_level]["grid"]
            if not (0 <= coordinates[0] < len(grid) and 0 <= coordinates[1] < len(grid[0])):
                raise ValueError(
                    f"Elevator '{elevator['id']}' has out-of-bounds coordinates {coordinates} in {label} on floor {floor_level}.")

    print("JSON map file is valid.")
