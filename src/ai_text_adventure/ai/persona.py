# src/ai_text_adventure/ai/persona.py

class Persona:
    """
    Defines an NPC’s system‐level instructions: backstory, core traits, behavior rules.
    """
    def __init__(self, npc_id: str, system_prompt: str):
        self.npc_id = npc_id
        self.system_prompt = system_prompt

    @staticmethod
    def load_from_json(path: str) -> dict:
        """
        Load a mapping of npc_id → system_prompt from a JSON file.
        """
        import json
        with open(path, "r") as f:
            return json.load(f)
