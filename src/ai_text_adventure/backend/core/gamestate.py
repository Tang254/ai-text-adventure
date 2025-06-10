from backend.model.item import load_items

class GameState:
    """
    Holds the full game state: player, map, and current floor.
    """
    from backend.model.player import Player
    from backend.model.map import GameMap

    def __init__(self, player: Player, game_map: GameMap, current_floor: int = 0):
        self.player = player
        self.map = game_map
        self.current_floor = current_floor

    @classmethod
    def new(cls) -> 'GameState':
        """
        Create a new GameState with a new Player and GameMap.
        """
        from backend.model.map import GameMap
        from backend.model.player import Player

        print("Creating new game state...")
        print("Loading map...")
        game_map = GameMap('map_og.json')

        starting_position = game_map.random_init_player()
        print(starting_position)

        print("Loading NPCs...")
        game_map.randomly_place_npcs(starting_position)
        print("Loading player...")
        player = Player.init_at_position(starting_position)
        print(player.position)
        return cls(player, game_map, 1)

    def load_from(self, data_dir: str) -> bool:
        """
        Load GameState from JSON files under `data_dir` (maps, NPC templates).
        """
        # TODO: read JSON, instantiate Player and GameMap -> We have to decide first on how to structure our json file
        raise NotImplementedError

    def save_to(self, data_dir: str) -> bool:
        """
        Persist current GameState back to files (for quick saves or debugging).
        """
        # TODO: write out JSON
        raise NotImplementedError
