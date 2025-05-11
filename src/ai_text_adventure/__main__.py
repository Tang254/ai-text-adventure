from ai_text_adventure.core.engine import GameEngine
from ai_text_adventure.core.gamestate import GameState
from ai_text_adventure.ai.dialogue_manager import DialogueManager
from ai_text_adventure.ai.function_handler import FunctionCallHandler
from ai_text_adventure.utils.random_utils import get_npc_persona_db_path
import os
from dotenv import load_dotenv

load_dotenv()

def unlock_door(door_id: str):
    # your real game‐logic implementation
    from ai_text_adventure.model.unlockable import Door
    # find the Door object by door_id and call door.unlock(state)…
    print(f"[GameLogic] unlocking door {door_id}")

def give_fragment(npc_id: str, fragment_id: str):
    # e.g. transfer an item from NPC to player
    print(f"[GameLogic] {npc_id} gives fragment {fragment_id}")

def main():
    # 1) Define the LLM-facing function schemas
    function_defs = [
        {
            "name": "unlock_door",
            "description": "Unlock a door in the facility",
            "parameters": {
                "type": "object",
                "properties": {
                    "door_id": {"type": "string", "description": "ID of the door to unlock"}
                },
                "required": ["door_id"]
            }
        },
        {
            "name": "give_fragment",
            "description": "Give a key fragment from an NPC",
            "parameters": {
                "type": "object",
                "properties": {
                    "npc_id":      {"type": "string", "description": "ID of the NPC"},
                    "fragment_id": {"type": "string", "description": "ID of the fragment"}
                },
                "required": ["npc_id","fragment_id"]
            }
        }
    ]

    # 2) Instantiate the FunctionCallHandler and register your real functions
    fn_handler = FunctionCallHandler()
    fn_handler.register("unlock_door", unlock_door)
    fn_handler.register("give_fragment", give_fragment)

    # 3) Load all NPC agents (system prompts live in data/npc_personas.json)
    personas_path = get_npc_persona_db_path()
    dialogue = DialogueManager.load_all(personas_path, function_defs)

    while True:
        inputt = input("> ")
        response = dialogue.ask("prof_giesl", inputt)
        print(f"Prof Giesl: {response.content}")

        """# 4) Load or create your GameState however you like
        state = GameState.load_from("data/")
    
        # 5) Wire everything into the GameEngine
        engine = GameEngine(state=state, dialogue=dialogue, fn_handler=fn_handler)
        engine.start()"""

if __name__ == "__main__":
    main()