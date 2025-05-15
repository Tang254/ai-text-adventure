from backend.core.gamestate import GameState
from backend.ai.dialogue_manager import DialogueManager
from backend.ai.function_handler import FunctionCallHandler
from backend.ai.chat_client import ChatClient
from backend.ai.npc_agent import NPCAgent
from backend.ai.context import Context

from typing import List, Dict, Any, Tuple, Union, Optional


class GameEngine:
    """
    The main game loop and input router.
    """

    def __init__(
        self,
        state: GameState,
        dialogue: DialogueManager,
        fn_handler: FunctionCallHandler,
        client: ChatClient,
    ):
        self.state = state
        self.dialogue = dialogue
        self.fn_handler = fn_handler
        self.client = client

    ### Initialization ###

    @classmethod
    def initialize(self) -> 'GameEngine':
        """
        Load the game state and initialize the game engine.
        """
        from backend.ai.persona import Persona
        # part of loading
        # self.state = GameState.load_from_file("path/to/savefile")
        # else
        state = GameState.new()
        func_handler = FunctionCallHandler()
        client = ChatClient()
        print("Loading Agents...")
        npc_agents = []
        for npc in state.map.npcs:
            # TODO: call method from npc to get system prompt
            persona = Persona(npc.id, "")
            context = Context()
            agent = NPCAgent(persona, client, context, func_handler)

        dialogue = DialogueManager(npc_agents)
        return GameEngine(state, dialogue, func_handler, client)

    ### Game State Management ###

    def get_player_fov(self) -> List[str]:
        """
        Get the player's field of view (FOV) based on their current position.#
        """
        pass

    def move_to(self, new_pos: Tuple[Union[Tuple[int], int]]) -> None:
        pass

    ### Game Loop ###

    def start(self):
        """
        Loads initial state, then enters the main input/output loop.
        """
        # TODO: print intro, maybe load from state
        while True:
            user_input = input("> ")
            if user_input.lower() in {"quit", "exit"}:
                break
            self.process_input(user_input)

    ### Input Processing ###

    def process_input(self, input_str: str):
        """
        Handle a raw player input:  
        - Pass to DialogueManager if it is NPC dialogue
        - Or interpret as a game command (move, inspect, use item, etc.)  
        - After LLM replies come back, route any function calls via fn_handler
        """
        # TODO: parse command vs. dialogue
        # Example
        chat_msg = self.dialogue.ask("some_npc_id", input_str)
        self.fn_handler.handle(chat_msg)
        print(chat_msg.content)


if __name__ == "__main__":
    engine = GameEngine.initialize()
