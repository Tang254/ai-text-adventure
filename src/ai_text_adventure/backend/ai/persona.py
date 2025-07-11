from backend.utils.random_utils import load_template, load_json
from backend.model.npc import NPC
from backend.model.player import Player
from functools import reduce


class Persona:
    """
    Defines an NPC’s system‐level instructions: backstory, core traits, behavior rules.
    """

    def __init__(self, npc: NPC):
        self.npc = npc
        self.npc_id = npc.id

        self.system_prompt, self.query_prompt = self.to_prompt()

    def to_prompt(self):
        """
        Maps structure description to a system prompt. 
        """
        if self.npc.is_narrator:
            return self.npc.background, "Player Input: {input}"

        def parse_vals(z):
            if isinstance(z, list):
                if not z:
                    return ""  # handle empty lists
                return reduce(
                    lambda x, y: f"{str(x)} | {str(y)} ", z) if len(z) > 1 else str(z[0])
            else:
                return str(z)

        character_description = "\n".join([f"{label}: {parse_vals(value)}" for label, value in zip(
            ["ID", "Description", "Traits", "Abilities", "Background", "Knowledge"],
            [self.npc_id, self.npc.description, self.npc.character_traits, self.npc.abilities, self.npc.background, self.npc.knowledge])])

        self.specific_instructions = load_json(
            "npc_instructions.json").get(self.npc_id, [])

        system_prompt = load_template("persona_system.txt").format(
            character_description=character_description, specific_instructions="\n".join(self.specific_instructions))
        query_prompt = load_template("persona_query.txt")

        return system_prompt, query_prompt


class Narrator:
    def __init__(self, player: Player):
        self.id = "narrator"
        self.system_prompt, self.query_prompt = self.to_prompt()
        self.player = player

    def to_prompt(self) -> str:
        """
        Maps structure description to a system prompt. 
        """

        system_prompt = load_template("narrator_system.txt")
        query_prompt = load_template("narrator_query.txt")

        return system_prompt, query_prompt


class Operator:
    def __init__(self, player: Player):
        self.id = "operator"
        self.system_prompt, self.query_prompt = self.to_prompt()
        self.player = player

    def to_prompt(self) -> str:
        """
        Maps structure description to a system prompt. 
        """

        system_prompt = load_template("operator_system.txt")
        query_prompt = load_template("operator_query.txt")

        return system_prompt, query_prompt
