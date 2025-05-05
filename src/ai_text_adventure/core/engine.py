from ai_text_adventure.core.gamestate import GameState
from ai_text_adventure.ai.dialogue_manager import DialogueManager
from ai_text_adventure.ai.function_handler import FunctionCallHandler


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