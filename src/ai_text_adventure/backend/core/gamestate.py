from backend.model.item import load_items
from typing import Dict
from backend.model.puzzle import Puzzle
from backend.model.events import Event


class GameState:
    """
    Holds the full game state: player, map, and current floor.
    """
    from backend.model.player import Player
    from backend.model.map import GameMap

    def __init__(self, player: Player, game_map: GameMap, current_floor: int = 0):
        self.player = player
        self.map = game_map
        self.current_map_render = None
        # [puzzleId, SubPuzzle], initially empty; enables access to puzzles by ID
        self.puzzles: Dict[str, Puzzle] = {}
        self.events: Dict[str, Event] = {}

    @classmethod
    def new(cls) -> 'GameState':
        """
        Create a new GameState with a new Player and GameMap.
        """
        from backend.model.map import GameMap
        from backend.model.player import Player
        from backend.model.puzzle import load_puzzles, SanityPuzzle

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

        # game_state object with player, map and current floor
        game_state = cls(player, game_map, 1)

        game_state.puzzles = load_puzzles(
            filename='puzzles.json',
            # Dict[str, NPC] that maps npcIDs to the actual NPC instances (objects of class NPC) in the game
            # Acts as a lookup table for load_puzzles() to resolve references between puzzles and NPCs
            # Example: If a puzzle in puzzles.json specifies "npc": "doctor", the game can quickly find the NPC object for "doctor"
            npc_registry={npc.id: npc for npc in game_map.npcs}
        )
        sanity_puzzle = game_state.puzzles.get("sanity_limit")
        # Check if the sanity puzzle exists and assign the player to it
        if isinstance(sanity_puzzle, SanityPuzzle):
            sanity_puzzle.player = player


        # load events
        game_state.events = {event.event_id: event for event in Event.load_from_dict(data_path='events.json')}
        print(game_state.events)
        return game_state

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
