import difflib
import json
import os
from typing import List
from wcwidth import wcswidth  # Import wcwidth to handle emoji widths

from backend.resources import JSON_DIR
from backend.templates import TEMPLATE_DIR
from pathlib import Path

import numpy as np
from typing import Dict, Tuple

import re

# Dynamically set the project's root directory
ROOT_DIR = Path(__file__).parent.parent.parent.parent  # /group-2


def get_direction(target_direction, player_direction) -> Dict:

    map_directions = {
        "forward-1": [-1, 0],
        "forward-2": [-1, 1],
        "forward-3": [-1, -1],
        "right": [0, 1],
        "left": [0, -1],
        "backward-1": [1, 0],
        "backward-2": [1, 1],
        "backward-3": [1, -1]
    }

    def signed_angle(a, b):
        return np.arctan2(a[0]*b[1] - a[1]*b[0], np.dot(a, b))
    angle_rad = signed_angle([-1, 0], player_direction)

    R = np.array([
        [np.cos(angle_rad), -np.sin(angle_rad)],
        [np.sin(angle_rad),  np.cos(angle_rad)]
    ], dtype=int)
    for k, v in map_directions.items():
        map_directions[k] = (R @ v).tolist()
    try:
        ret_val = {str(v): k for k, v in map_directions.items()}[str(target_direction)]
    except Exception as e:
        ret_val = "forward-1"

    return ret_val


def get_direction_vector(source: Tuple[int, int], target: Tuple[int, int]) -> Tuple[int, int]:

    direction = np.array(target) - np.array(source)
    direction = [1 if x == 2 else -1 if x == -2 else x.item()
                 for x in direction]
    return direction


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


def visualize_player_bars(player):
    """
    Visualize the player's health and sanity bars, showing lost health/sanity as a different character.
    Also display player statuses as emojis.
    """
    health_bar = player.health_bar
    sanity_bar = player.sanity_bar

    total_blocks = 10
    health_blocks = health_bar.current // (health_bar.max // total_blocks)
    lost_health_blocks = total_blocks - health_blocks
    health_bar_str = (
        f"Health: {'█' * health_blocks}{'░' * lost_health_blocks} ({health_bar.current}/{health_bar.max})"
    )

    sanity_blocks = sanity_bar.current // (sanity_bar.max // total_blocks)
    lost_sanity_blocks = total_blocks - sanity_blocks
    sanity_bar_str = (
        f"Sanity: {'█' * sanity_blocks}{'░' * lost_sanity_blocks} ({sanity_bar.current}/{sanity_bar.max})"
    )

    # Status emoji mapping
    status_emojis = {
        "HEALTHY": "💪",
        "POISONED": "☠️",
        "LOSING_SANITY": "😵‍💫",
        "INSANE": "🤪",
        "DEAD": "💀"
    }
    # Collect active statuses (except HEALTHY if others are present)
    active_statuses = [key for key in player.status if player.status[key]]
    if not active_statuses:
        active_statuses = ["HEALTHY"]
    elif "HEALTHY" in active_statuses and len(active_statuses) > 1:
        active_statuses.remove("HEALTHY")

    status_str = " ".join(status_emojis.get(s, s) for s in active_statuses)

    return f"{status_str}\n{health_bar_str}\n{sanity_bar_str}".replace('\n', '<br>')


def visualize_npc_bars(npc):
    """
    Visualize the npc's trust and anger bars.
    """
    trust_bar = npc.trust
    anger_bar = npc.anger

    total_blocks = 10
    trust_blocks = trust_bar.current // (trust_bar.max // total_blocks)
    lost_trust_blocks = total_blocks - trust_blocks
    trust_bar_str = (
        f"trust: {'█' * trust_blocks}{'░' * lost_trust_blocks} ({trust_bar.current}/{trust_bar.max})"
    )

    anger_blocks = anger_bar.current // (anger_bar.max // total_blocks)
    lost_anger_blocks = total_blocks - anger_blocks
    anger_bar_str = (
        f"anger: {'█' * anger_blocks}{'░' * lost_anger_blocks} ({anger_bar.current}/{anger_bar.max})"
    )

    return f"{trust_bar_str}\n{anger_bar_str}".replace('\n', '<br>')

def matches_solve_pattern(cmd: str, patterns: list[str]) -> bool:

    c = cmd.lower()
    print(c)
    print(patterns)
    for pat in patterns:
        if pat.lower() in cmd:
            return True

        if pat.startswith(".*") or pat.endswith(".*"):
            if re.match(pat, c):
                return True
    return bool(difflib.get_close_matches(c, patterns, n=1, cutoff=0.8))


