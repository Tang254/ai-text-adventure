class Persona:
    """
    Defines an NPC’s fixed ‘system’ prompt: backstory, traits, instructions.
    """
    def __init__(self, npc_id: str, system_prompt: str):
        self.npc_id = npc_id
        self.system_prompt = system_prompt