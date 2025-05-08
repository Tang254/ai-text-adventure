from ai_text_adventure.core.engine import GameEngine
from ai_text_adventure.core.gamestate import GameState
from ai_text_adventure.ai.dialogue_manager import DialogueManager
from ai_text_adventure.ai.function_handler import FunctionCallHandler
from dotenv import load_dotenv
import json

load_dotenv()

# Convert the JSON data into a Python object and store it in 'combination_rules'.
with open("combinations.json", "r", encoding="utf-8") as f:
    combination_rules = json.load(f)

def main():

    engine = GameEngine(
    )
    engine.start()

if __name__ == "__main__":
    main()