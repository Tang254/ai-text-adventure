import json
import os
from typing import List
from wcwidth import wcswidth  # Import wcwidth to handle emoji widths

from backend.resources import JSON_DIR
from backend.templates import TEMPLATE_DIR
from pathlib import Path


# Dynamically set the project's root directory
ROOT_DIR = Path(__file__).parent.parent.parent.parent  # /group-2


def get_npc_persona_db_path():
    """Returns the path to the npc_personas database file."""
    return ROOT_DIR / "data_dir" / "npc_personas.json"


def load_json(file: str, write: bool = False) -> dict:
    """
    Load a JSON file and return its content as a dictionary.
    """
    with open(os.path.join(JSON_DIR, file), "r+" if write else "r", encoding="utf-8") as f:
        return json.load(f)


def load_template(file: str) -> dict:
    """
    Load a JSON file and return its content as a dictionary.
    """
    with open(os.path.join(TEMPLATE_DIR, file), "r", encoding="utf-8") as f:
        return f.read()


def visualize_map(floor_grid: List[List[object]], floor: int) -> str:
    """
    Visualize the map in a human-readable format.
    """
    from backend.model.room import Room, Corridor
    from backend.model.unlockable import ElevatorLink

    # Symbols for visualization
    door_locked_symbol = "🔒"
    door_unlocked_symbol = "🔓"
    npc_symbol = "👤"
    item_symbol = "📦"
    door_emoji = "🚪"
    elevator_emoji_up = "⇧"
    elevator_emoji_down = "⇩"

    # Fixed cell dimensions
    CELL_WIDTH = 15  # Fixed width for each cell
    CELL_HEIGHT = 3  # Fixed height for each cell

    # Create the horizontal border
    border = "+" + ("-" * CELL_WIDTH + "+") * len(floor_grid[0])
    # Print the grid with fixed-width and fixed-height cells
    output = [border]  # Start with the top border
    for row in floor_grid:
        # Prepare each row with fixed height
        row_lines = [[""] * len(row) for _ in range(CELL_HEIGHT)]
        for col_idx, cell in enumerate(row):
            if isinstance(cell, (Corridor, Room, ElevatorLink)):
                # Start with the cell ID
                cell_content = f"{cell.id}"

                # Add door symbol if the cell has a door
                if hasattr(cell, "door") and cell.door:
                    cell_content += (
                        door_emoji +
                        (door_unlocked_symbol if not cell.door.locked else door_locked_symbol)
                    )

                elif hasattr(cell, "from_pos"):

                    cell_content += (
                        (elevator_emoji_up if cell.from_pos[1] == floor else elevator_emoji_down) +
                        (door_unlocked_symbol if not cell.locked else door_locked_symbol)
                    )

                # Add NPC symbol if the cell has NPCs
                if hasattr(cell, "_npcs") and cell.get_npcs():
                    cell_content += f" {npc_symbol}"

                # Add item symbol if the cell has items
                if hasattr(cell, "items") and cell.items:
                    cell_content += f" {item_symbol}"

                # Adjust content to fit the fixed width, accounting for emoji widths
                content_width = wcswidth(cell_content)
                padding = max(0, CELL_WIDTH - content_width)
                left_padding = padding // 2
                right_padding = padding - left_padding
                cell_lines = [f"{' ' * left_padding}{cell_content}{' ' * right_padding}"] + [
                    " " * CELL_WIDTH
                ] * (CELL_HEIGHT - 1)
            else:
                # For empty cells
                cell_lines = ["Empty".center(
                    CELL_WIDTH)] + [" " * CELL_WIDTH] * (CELL_HEIGHT - 1)

            # Add the cell's lines to the row
            for line_idx in range(CELL_HEIGHT):
                row_lines[line_idx][col_idx] = cell_lines[line_idx]

        # Add the row's lines to the output
        for line in row_lines:
            output.append("|" + "|".join(line) + "|")
        output.append(border)  # Add in-between row separator
    return "\n".join(output)  # Join all lines into a single string
