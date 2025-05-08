from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ai_text_adventure.model.player import Player
    from ai_text_adventure.model.map import GameMap


class GameState:
    """
    Holds the full game state: player, map, and current floor.
    """
    
    def __init__(self, player: Player, game_map: GameMap, current_floor: int = 0):
        self.player = player
        self.map = game_map
        self.current_floor = current_floor

    def load_from(data_dir: str) -> "GameState":
        """
        Load GameState from JSON files under `data_dir` (maps, NPC templates).
        """
        # TODO: read JSON, instantiate Player and GameMap -> We have to decide first on how to structure our json file
        raise NotImplementedError

    def save_to(self, data_dir: str):
        """
        Persist current GameState back to files (for quick saves or debugging).
        """
        # TODO: write out JSON
        raise NotImplementedError