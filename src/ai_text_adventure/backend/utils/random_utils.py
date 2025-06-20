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
    ])
    for k, v in map_directions.items():
        map_directions[k] = np.round((R @ v)).astype(int).tolist()
    # print(map_directions)
    # print(tuple(target_direction))
    # print({tuple(v): k for k, v in map_directions.items()})
    return {tuple(v): k for k, v in map_directions.items()}[tuple(target_direction)]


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


def visualize_map(map_obj, player_pos, visited=None) -> str:
    """
    Visualize the map in a human-readable format.
    """
    from backend.model.room import Room, Corridor
    from backend.model.unlockable import ElevatorLink

    assert visited is not None, "visited list must be provided"
    floor = player_pos[1]
    px, py = player_pos[0]
    floor_grid = map_obj.floors[floor-1].floor_grid

    # Symbols for visualization
    door_locked_symbol = "🔒"
    door_unlocked_symbol = "🔓"
    door_emoji = "🚪"
    elevator_emoji_up = "⇧"
    elevator_emoji_down = "⇩"
    links_to_vis = []
    # Fixed cell dimensions
    CELL_WIDTH = 9  # Fixed width for each cell
    CELL_HEIGHT = 3  # Fixed height for each cell

    # Create the horizontal border
    border = "+" + ("-" * CELL_WIDTH + "+") * len(floor_grid[0])
    # Print the grid with fixed-width and fixed-height cells
    output = [border]  # Start with the top border
    for y, row in enumerate(floor_grid):
        # Prepare each row with fixed height
        row_lines = [[""] * len(row) for _ in range(CELL_HEIGHT)]
        for col_idx, cell in enumerate(row):
            if isinstance(cell, (Corridor, Room, ElevatorLink)) and ([col_idx, y], floor) in visited:
                # Start with the cell ID
                cell_content = ""
                print(cell.id, floor)
                # Add door symbol if the cell has a door
                if hasattr(cell, "door") and cell.door:
                    cell_content += (
                        door_emoji +
                        (door_unlocked_symbol if not cell.door.locked else door_locked_symbol)
                    )
                    links_to_vis.append(
                        [([col_idx, y], floor), cell.door.connects_to])

                elif hasattr(cell, "from_pos"):

                    cell_content += (
                        (elevator_emoji_up if cell.from_pos[1] == floor else elevator_emoji_down) +
                        (door_unlocked_symbol if not cell.locked else door_locked_symbol)
                    )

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
                cell_lines = ["".center(
                    CELL_WIDTH)] + [" " * CELL_WIDTH] * (CELL_HEIGHT - 1)

            # Add the cell's lines to the row
            for line_idx in range(CELL_HEIGHT):
                row_lines[line_idx][col_idx] = cell_lines[line_idx]

        # Add the row's lines to the output
        for line in row_lines:
            output.append("|" + "|".join(line) + "|")
        output.append(border)  # Add in-between row separator
    return "\n".join(output)  # Join all lines into a single string


class MapVisualizer:
    """
    Class to visualize the map in a human-readable format.
    """

    def __init__(self, map_obj, player_pos, visited=None):
        self.map_obj = map_obj
        self.player_pos = player_pos
        self.visited = visited
        self.id_map = []
        self.links = []
        self.mappings = {(0, 0): (0, 1), (0, 1): (0, 3), (0, 2): (0, 5),
                         (1, 0): (2, 1), (1, 1): (2, 3), (1, 2): (2, 5),
                         (2, 0): (4, 1), (2, 1): (4, 3), (2, 2): (4, 5)}

    def initialize(self):
        for y, row in enumerate(self.map_obj.floors[self.player_pos[1]-1].floor_grid):
            id_row = []
            for x, cell in enumerate(row):
                id_row.append(cell.id)
                if cell.id[0] == "r":
                    connected_corridor = cell.door.connects_to if hasattr(
                        cell, 'door') else None
                    if connected_corridor:
                        self.links.append((cell.id, connected_corridor))
                if cell.id[0] == "c":
                    connected_corridors = cell.leads_to if hasattr(
                        cell, 'leads_to') else []
                    for connected_corridor in connected_corridors:
                        if (connected_corridor[0] != "d") and (cell.id, connected_corridor) not in self.links and (connected_corridor, cell.id) not in self.links:
                            self.links.append(
                                (cell.id, connected_corridor))
            self.id_map.append(id_row)

    def visualize(self):
        import networkx as nx
        import matplotlib
        import matplotlib.pyplot as plt
        import io

        matplotlib.use("Agg")

        G = nx.Graph()
        positions = {}  # To store positions for visualization
        vis_nodes = [[], []]
        invis_nodes = [[], []]
        # Assuming id_map is a grid of cell IDs
        distortion = 0
        for y, row in enumerate(self.id_map):
            distortion += 0.5
            for x, cell_id in enumerate(row):
                # -y to orient visually like a grid
                if [y, x] == self.player_pos[0]:
                    G.add_node(cell_id, label="✖", pos=(
                        (x+distortion)/2, -y/4))
                    vis_nodes[0].append([cell_id, "✖"])
                    vis_nodes[1].append("#D4AF37")  # Indigo (room)

                elif ([y, x], self.player_pos[1]) in self.visited:
                    if cell_id[0] == "r":
                        G.add_node(cell_id, label="◧", pos=(
                            (x+distortion)/2, -y/4))
                        vis_nodes[0].append([cell_id, "◧"])
                        vis_nodes[1].append("#441717")  # Indigo (room)

                    elif cell_id[0] == "c":
                        # Dark olive green (corridor)
                        G.add_node(cell_id, label="╰╭",
                                   pos=((x+distortion)/2, -y/4))
                        vis_nodes[0].append([cell_id, "╰╭"])
                        vis_nodes[1].append("#2B1D0F")  # Indigo (room)
                    elif cell_id[0] == "e":
                        G.add_node(cell_id, label="⬆⬇",
                                   pos=((x+distortion)/2, -y/4))
                        vis_nodes[0].append([cell_id, "⬆⬇"])
                        vis_nodes[1].append("#081A4B")  # Indigo (room)
                else:
                    G.add_node(cell_id, label="", pos=((x+distortion)/2, -y/4))
                    invis_nodes[0].append([cell_id, ""])
                    invis_nodes[1].append("#000000")

                positions[cell_id] = ((x+distortion)/2, -y/4)

        # Add edges
        vis_edges = set()
        invis_edges = set()
        vis_ids = [item[0] for item in vis_nodes[0]]
        invis_ids = [item[0] for item in invis_nodes[0]]
        print(vis_nodes)
        for link in self.links:
            if link[0] in vis_ids and link[1] in vis_ids:
                vis_edges.add((link[0], link[1]))
            else:
                invis_edges.add((link[0], link[1]))

        pos = nx.spring_layout(G, seed=42)

        # Create figure with transparent background
        fig, ax = plt.subplots(figsize=(3, 3), facecolor='none')
        ax.set_facecolor('none')  # transparent axes background

        # Visible
        nx.draw_networkx_nodes(G, positions, nodelist=vis_ids,  # labels=vis_labels,
                               node_color=vis_nodes[1],
                               node_size=800, ax=ax, node_shape="s")

        # Invisible
        nx.draw_networkx_nodes(G, positions, nodelist=invis_ids,  # labels=invis_labels,
                               node_color=invis_nodes[1],
                               node_size=0, ax=ax, node_shape="s")
        # Draw visible edges
        nx.draw_networkx_edges(G, positions, edgelist=list(
            vis_edges), edge_color='white', width=2, ax=ax)

        # Optional: draw invisible edges with alpha=0 or width=0 (if needed for layout consistency)
        nx.draw_networkx_edges(G, positions, edgelist=list(
            vis_edges), edge_color='none', width=0, ax=ax)

        labels = nx.get_node_attributes(G, 'label')  # extract custom labels
        nx.draw_networkx_labels(G, positions, labels=labels,
                                font_size=10, font_color='white', ax=ax)

        ax.axis('off')
        # Save figure to in-memory bytes buffer with transparent background
        buf = io.BytesIO()
        plt.savefig(buf, format='png', transparent=True,
                    bbox_inches='tight', pad_inches=0)
        plt.close(fig)

        buf.seek(0)

        # from PIL import Image
        # img = Image.open(buf)
        # img.show()

        return buf


def visualize_map_blocks(map_obj, player_pos, visited=None):
    """
    Visualize the map using block emojis.
    - map_obj: object with .grid attribute (3D: floor -> rows -> cols)
    - player_pos: [[x, y], floor]
    - visited: set of (floor, x, y) tuples
    """
    assert visited is not None, "visited set must be provided"

    viz = MapVisualizer(map_obj, player_pos, visited)
    viz.initialize()
    return viz.visualize()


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
        "HEALTHY": "✨",
        "POISONED": "⚕️",
        "LOSING_SANITY": "🕯️",
        "INSANE": "🌀",
        "DEAD": "🪦"
    }
    # Collect active statuses (except HEALTHY if others are present)
    active_statuses = [key for key in player.status]
    if not active_statuses:
        active_statuses = ["HEALTHY"]
    elif "HEALTHY" in active_statuses and len(active_statuses) > 1:
        active_statuses.remove("HEALTHY")

    status_str = "&nbsp;&nbsp;".join(
        status_emojis.get(s, s) for s in active_statuses)  # Fill with empty blocks

    return (status_str + "\n\n" + f"{health_bar_str}\n\n{sanity_bar_str}").replace('\n', '<br>')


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
        f"Trust: {'█' * trust_blocks}{'░' * lost_trust_blocks} ({trust_bar.current}/{trust_bar.max})"
    )

    anger_blocks = anger_bar.current // (anger_bar.max // total_blocks)
    lost_anger_blocks = total_blocks - anger_blocks
    anger_bar_str = (
        f"Anger: {'█' * anger_blocks}{'░' * lost_anger_blocks} ({anger_bar.current}/{anger_bar.max})"
    )

    return (f"【 {npc.id} 】 \n\n" + f"{trust_bar_str}\n\n{anger_bar_str}").replace('\n', '<br>')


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
