from typing import List
from ai_text_adventure.model.inventory import Inventory
from ai_text_adventure.model.ability import Ability
from ai_text_adventure.model.traits import CharacterTrait

class NPC:
    """
    A NPC with trust/anger bars, inventory, and abilities.
    """
    def __init__(
        self,
        id: str,
        background: str,
        knowledge: str,
        character_traits: List[CharacterTrait],
        abilities: List[Ability],
        is_key_npc: bool = False,
    ):
        self.id = id
        self.background = background
        self.knowledge = knowledge
        self.character_traits = character_traits
        self.abilities = abilities
        self.inventory = Inventory()
        self.trust = 0    # scale 0–100
        self.anger = 0    # scale 0–100
        self.position = []  # assigned at runtime (didnt decide how tho: room / grid / ??? )
        self.is_key_npc = is_key_npc

    def reply(self, player_message: str, context: List[str]) -> str:
        """
        Return the NPC's chat reply given the player's last input and recent context.
        """
        pass

    def update_bars(self, outcome: dict) -> None:
        """
        Adjust trust/anger based on the latest interaction outcome.
        """
        pass

    def give_item(self, item_id: str) -> None:
        """
        Transfer an item from NPC to player (or vice versa).
        """
        pass

    def use_ability(self, ability_name: str, state) -> None:
        """
        Trigger one of this NPC’s special abilities.
        """
        pass