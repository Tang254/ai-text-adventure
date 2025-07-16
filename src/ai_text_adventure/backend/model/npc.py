from typing import List, Union, Tuple, Optional
from backend.model.traits import CharacterTrait
from backend.model.bar import Bar, BarName
from backend.model.inventory import Inventory
from backend.model.ability import Ability
from backend.model.item import Item


class NPC:
    """
    A NPC with trust/anger bars, inventory, and abilities.
    """

    def __init__(
        self,
        id: str,
        description: str,
        background: str,
        knowledge: str,
        character_traits: List[CharacterTrait],
        abilities: List[Ability],
        is_key_npc: bool = False,
        floor: int = None,
        is_narrator=False
    ):
        self.id = id
        self.description = description
        self.background = background
        self.knowledge = knowledge
        self.character_traits = character_traits
        self.abilities = abilities
        self.inventory = Inventory()
        self.floor = floor  # assigned at runtime
        self.trust = Bar(name="Trust", max_value=100,
                         current=0)    # scale 0–100
        self.anger = Bar(name="Anger", max_value=100,
                         current=0)    # scale 0–100
        self.position = Tuple[Union[Tuple[int], int]]  # assigned at runtime
        self.is_key_npc = is_key_npc
        self.is_narrator = is_narrator
        self.trust_block = False

    def return_npc_info(self) -> str:
        """
        This method prepares NPC information to be used by the LLM for generating responses.
        It returns a string containing relevant NPC data that will help the LLM understand
        how this character should respond.

        Parameters:
            player_message (str): The latest message from the player
            context (List[str]): Recent conversation history or relevant game context

        Returns:
            str: A formatted string containing NPC information for the LLM
        """
        # Create a string with NPC information to guide the LLM response
        npc_info = {
            "id": self.id,
            "description": self.description,
            "background": self.background,
            "knowledge": self.knowledge,
            "traits": [trait.name.lower() for trait in self.character_traits],
            "abilities": [ability.name for ability in self.abilities],
            "trust_level": self.trust.current,
            "anger_level": self.anger.current,
            "is_key_npc": self.is_key_npc
        }
        

        # The LLM call will be implemented in the backend.ai module
        # This method just prepares the NPC information
        return str(npc_info)
    
    def get_abilities(self)-> str:
        """
        Returns a string representation of the NPC's abilities.
        """
        if not self.abilities:
            return "This NPC has no abilities."
        
        abilities_str = ", ".join([f"{ability.name}: {ability.description}" for ability in self.abilities])
        return f"Abilities: {abilities_str}"

    def unblock_trust(self):
        """Allow this NPC's trust to start increasing."""
        self.trust_block = False

    def update_trust(self, amount: int) -> int:
        """
        Update NPC's trust bar. Positive amount increases trust, negative amount decreases it.
        Parameters:
            amount (int): Amount to change trust by (can be positive or negative)
        """
        if self.trust_block or amount == 0:
            print(f"You cannot increase trust with {self.id}. You might need something to clear the mind of {self.id}.")
            return

        # Clamp amount to [-10, 10]
        clamped_amount = max(min(amount, 25), -25)
        if clamped_amount < 0:
            change_amount = self.trust.decrease(abs(clamped_amount))
        else:
            change_amount = self.trust.increase(clamped_amount)
        return change_amount

    def update_anger(self, amount: int) -> int:
        """
        Update NPC's anger bar. Positive amount increases anger, negative amount decreases it.
        Parameters:
            amount (int): Amount to change anger by (can be positive or negative)
        """
        clamped_amount = max(min(amount, 25), -25)
        if clamped_amount < 0:
            change_amount = self.anger.decrease(abs(clamped_amount))
        else:
            change_amount = self.anger.increase(clamped_amount)
        return change_amount

    # def update_bars(self, bar_name: BarName, change: int) -> None:
    #     """
    #     Adjust trust/anger based on the latest interaction outcome.
    #     Parameters:
    #         bar (Bar): The bar to update (trust or anger)
    #         change (int): Amount to change the bar by (positive to increase, negative to decrease)
    #     """
    #     match bar_name:
    #         case BarName.trust:
    #             bar = self.trust
    #         case BarName.anger:
    #             bar = self.anger
    #         case _:
    #             raise ValueError(f"Cannot update {bar_name} for NPC")

    #     if change > 0:
    #         bar.increase(change)
    #     else:
    #         bar.decrease(abs(change))

    def give_item(self, item_id: str, receiver_inventory: Inventory) -> Optional[Item]:
        """
        Transfer an item from NPC to player (or vice versa).
        """
        from backend.model.inventory import Inventory
        for item in self.inventory.items:
            if item.id == item_id:
                self.inventory.remove_item(item)
                receiver_inventory.add_item(item)
                return item
        return None

    # def use_ability(self, ability_name: str, state) -> None:
    #     """
    #     Trigger one of this NPC's special abilities.
    #     """
    #     if ability is None:
    #         return
    #     ability.logic(bar)

    def __str__(self):
        return f"{self.id} | trust: {self.trust.current}/{self.anger.max}"

    @classmethod
    def load_floor_npcs(cls, json_file_path: str, floor: int, side_npc_count: int) -> List['NPC']:
        """
        Load NPCs from a JSON file, including KeyNPCs and rules for SideNPC generation.
        """
        from backend.utils.random_utils import load_json
        data = load_json(json_file_path, write=False)
        key_npcs = cls.parse_npcs(
            data.get("key_npcs", []), is_key_npc=True, floor=floor)
        floor_specific_templates = [npc for npc in data.get(
            "side_npc_templates", []) if npc.get("floor") == floor]
        side_npcs = cls.generate_side_npcs(
            floor_specific_templates, count=side_npc_count)
        print(key_npcs)
        print(side_npcs)
        return key_npcs + side_npcs

    @classmethod
    def parse_npcs(cls, npc_dicts: List[dict], is_key_npc: bool, floor: int) -> List['NPC']:
        """
        Parse a list of NPC dicts into NPC objects.
        """
        from backend.model.ability import Ability, Attack, Healing, Poison
        from backend.model.traits import CharacterTrait

        npcs = []
        for npc_data in npc_dicts:
            if npc_data.get("floor") != floor:
                continue
            abilities_dicts = npc_data.get("abilities", [])
            abilities = []
            for i, ability in enumerate(abilities_dicts):
                if ability["name"] == "Attack":
                    abilities.append(Attack(
                        name=ability["name"],
                        description=ability["description"],
                        attack_power=ability.get("power", 10)
                    ))
                elif ability["name"] == "Heal":
                    abilities.append(Healing(
                        name=ability["name"],
                        description=ability["description"],
                        heal_power=ability.get("power", 10)
                    ))
                elif ability["name"] == "Poison":
                    abilities.append(Poison(
                        name=ability["name"],
                        description=ability["description"],
                        dot=ability.get("power", 1)
                    ))
                else:
                    abilities.append(Ability(
                        name=ability["name"],
                        description=ability["description"]
                    ))
                print("TEST", npc_data["id"], abilities[i].__class__.__name__)
            npc = NPC(
                id=npc_data["id"],
                description=npc_data.get("description", ""),
                background=npc_data.get("background", ""),
                knowledge=npc_data.get("knowledge", ""),
                character_traits=CharacterTrait.get_trait_by_names(
                    [trait.upper() for trait in npc_data.get("traits", [])]),
                abilities=abilities,
                is_key_npc=is_key_npc,
                floor=npc_data.get("floor", None),
            )

            # Add inventory items if they exist in the JSON
            if "inventory" in npc_data and npc_data["inventory"]:
                for item_data in npc_data["inventory"]:
                    try:
                        # Create an item from the dictionary and add it to the NPC's inventory
                        npc.inventory.add_item_from_dict(item_data)
                    except Exception as e:
                        print(
                            f"Error adding item {item_data.get('id', 'unknown')} to {npc.id}: {str(e)}")

            npcs.append(npc)
        return npcs

    @classmethod
    def generate_side_npcs(cls, templates: List[dict], count: int) -> List['NPC']:
        """
        Generate side NPCs using LLM based on floor-specific templates.
        """
        import random
        from backend.model.ability import Ability
        from backend.model.traits import CharacterTrait
        from backend.ai.generate_npc import generate_npc

        side_npcs = []
        if templates == [] or count == 0:
            return []

        # Get the floor from the template
        floor = templates[0].get("floor") if templates else None
        
        # Track assigned organ containers for floor 2
        assigned_organ_containers = []

        for i in range(count):
            npc_id = f"side_npc_{floor}_{i}"

            npc_data = generate_npc(
                templates[0] if templates else {},
                npc_id,
                floor,
                assigned_organ_containers if floor == 2 else None
            )

            traits = CharacterTrait.get_trait_by_names(
                [trait.upper() for trait in npc_data.get("traits", [])]
            )

            abilities = [
                Ability(a["name"], a["description"])
                for a in npc_data.get("abilities", [])
            ]

            npc = NPC(
                id=npc_id,
                description=npc_data.get("description", ""),
                background=npc_data.get("background", ""),
                knowledge=npc_data.get("knowledge", ""),
                character_traits=traits,
                abilities=abilities,
                is_key_npc=False,
                floor=floor
            )

            if floor == 3:
                npc.anger.current = 100  # Set anger to max for floor 3
                npc.trust_block = True  # Block trust updates on floor 3

            if "inventory" in npc_data:
                for item in npc_data["inventory"]:
                    npc.inventory.add_item_from_dict(item)
                    # Track assigned organ containers for floor 2
                    if floor == 2 and isinstance(item, dict) and item.get("id", "").startswith("organ_container_"):
                        assigned_organ_containers.append(item["id"])

            side_npcs.append(npc)

        return side_npcs


class MimicNPC(NPC):
    """
    A special NPC that mimics player's speech patterns using LLM analysis of chat history.
    Used for selfconversation when player sanity drops below a threshold (30).
    """

    def __init__(
            self,
            context,
            **kwargs
    ):
        super().__init__(**kwargs)
        self.context = context
        # flag: with if npc.is_mimic: different logic usable
        self.is_mimic = True

    # generates response based on players current input and context
    def generate_response(self, player_input: str) -> str:
        from backend.ai.generate_npc import generate_mimic_response

        response = generate_mimic_response(
            chat_history=self.context.get_recent(),
            # current player message that the NPC will respond to
            player_input=player_input
        )
        self.context.add_message(player_input)
        self.context.add_message(response)
        return response.content


# test
if __name__ == "__main__":
    # from backend.model.player import Player
    # from backend.model.ability import Healing,Poison
    from backend.utils.random_utils import load_json
    import json

    raw_data = load_json("NPC.json", write=False)
    print("Raw JSON data for first key NPC:")
    first_npc = raw_data.get("key_npcs", [])[
        0] if raw_data.get("key_npcs") else {}
    # print(f"Traits in JSON: {first_npc.get('traits', [])}")
    # print(f"Inventory in JSON: {json.dumps(first_npc.get('inventory', []), indent=2)}")

    npcs = NPC.load_floor_npcs("NPC.json", 2, 1)

    for i, npc in enumerate(npcs):
        print(f"\n===== NPC {i+1}: {npc.id} =====")
        print(f"Is key NPC: {npc.is_key_npc}")
        print(f"Floor: {npc.floor}")
        print(
            f"Trust/Anger: {npc.trust.current}/{npc.trust.max} | {npc.anger.current}/{npc.anger.max}")

        print("\nBackground:")
        print(npc.background[:100] +
              "..." if len(npc.background) > 100 else npc.background)

        print("\nKnowledge:")
        print(npc.knowledge[:100] +
              "..." if len(npc.knowledge) > 100 else npc.knowledge)

        print("\nTraits:")
        if npc.character_traits:
            for trait in npc.character_traits:
                print(f"- {trait.name}: {trait.description[:50]}...")
        else:
            print("No traits defined")

        print("\nAbilities:")
        if npc.abilities:
            for ability in npc.abilities:
                print(f"- {ability.name}: {ability.description}")
        else:
            print("No abilities defined")

        print("\nInventory:")
        if npc.inventory.items:
            for item in npc.inventory.items:
                print(f"- {item.id}: {item.name} - {item.description}")
        else:
            print("No items in inventory")

        print("\n" + "=" * 50)

    # for npc in npcs:
    #     print(npc)
    #     for trait in npc.character_traits:
    #         print(f"{trait.trait} | {trait.description}")
    #     print("##" * 50)

    # user = Player(None,[0,0])

    # npc1 = NPC("1","bg","kl",[],[Healing("heal","health_bar increased",5)])

    # npc1.use_ability(npc1.abilities[0],user.health_bar)

    # print(user.health_bar)

    # npc1 = NPC("2","bg","kl",[],[Poison("poison","health_bar decreased",15)])

    # npc1.use_ability(npc1.abilities[0],user.sanity_bar)

    # print(user.sanity_bar)
