from ai_text_adventure.core.engine import GameEngine
from ai_text_adventure.core.gamestate import GameState
from ai_text_adventure.ai.dialogue_manager import DialogueManager
from ai_text_adventure.ai.function_handler import FunctionCallHandler
from dotenv import load_dotenv

load_dotenv()


def main():

    engine = GameEngine(
    )
    engine.start()

if __name__ == "__main__":
    main()