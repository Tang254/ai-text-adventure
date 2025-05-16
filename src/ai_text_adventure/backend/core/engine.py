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
    ):
        self.state = state
        self.dialogue = dialogue
        self.fn_handler = fn_handler
        self.in_dialogue = {"npc_id": None}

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
        dialogue = DialogueManager.load_all(state.map.npcs)
        return GameEngine(state, dialogue, func_handler)

    ### Game State Management ###

    def get_player_fov(self) -> List[str]:
        """
        Get the player's field of view (FOV) based on their current position.#
        """
        pass

    def move_to(self, new_pos: Tuple[Union[Tuple[int], int]]) -> None:
        pass

    # Game Loop ### uncessary since we are using Flask for api

    # def start(self):
    #     """
    #     Loads initial state, then enters the main input/output loop.
    #     """
    #     # TODO: print intro, maybe load from state
    #     while True:
    #         user_input = input("> ")
    #         if user_input.lower() in {"quit", "exit"}:
    #             break
    #         self.process_input(user_input)

    ### Input Processing ###
    def enter_dialogue(self, npc_id: str) -> None:
        """
        Enter dialogue with a specific NPC.
        """
        chat_msg = self.dialogue.ask(npc_id, "")
        self.in_dialogue["npc_id"] = npc_id

        return chat_msg.content

    def exit_dialogue(self, npc_id: str) -> None:
        """
        Enter dialogue with a specific NPC.
        """
        chat_msg = self.dialogue.ask(npc_id, "Bye for now.")
        self.in_dialogue["npc_id"] = None

        return chat_msg.content

    def process_input(self, input_str: str):
        """
        Handle a raw player input:  
        - Pass to DialogueManager if it is NPC dialogue
        - Or interpret as a game command (move, inspect, use item, etc.)  
        - After LLM replies come back, route any function calls via fn_handler
        """
        # TODO: parse command vs. dialogue
        # Example
        if self.in_dialogue["npc_id"]:
            chat_msg = self.dialogue.ask(self.in_dialogue["npc_id"], input_str)
            return chat_msg.content, "NPC"
            # self.fn_handler.handle(chat_msg)

        return "Nothing happened.", "Narrator"


if __name__ == "__main__":
    engine = GameEngine.initialize()
