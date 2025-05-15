# src/backend/ai/persona.py

class Persona:
    """
    Defines an NPC’s system‐level instructions: backstory, core traits, behavior rules.
    """

    def __init__(self, npc_id: str, structure_description: str):
        self.npc_id = npc_id
        self.system_prompt = self.to_prompt(structure_description)

    def to_prompt(self, path: str) -> str:
        """
        Maps structure description to a system prompt.
        """
        return ""
