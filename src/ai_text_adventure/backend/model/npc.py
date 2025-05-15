from typing import List, Union, Tuple
from backend.model.traits import CharacterTrait
from backend.model.bar import Bar, BarName
from backend.model.inventory import Inventory
from backend.model.ability import Ability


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
        floor: int = None,
    ):
        self.id = id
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

    def reply(self, player_message: str, context: List[str]) -> str:
        """
        Return the NPC's chat reply given the player's last input and recent context.
        """
        pass

    def update_bars(self, bar_name: BarName, change: int) -> None:
        """
        Adjust trust/anger based on the latest interaction outcome.
        Parameters:
            bar (Bar): The bar to update (trust or anger)
            change (int): Amount to change the bar by (positive to increase, negative to decrease)
        """
        match bar_name:
            case BarName.trust:
                bar = self.trust
            case BarName.anger:
                bar = self.anger
            case _:
                raise ValueError(f"Cannot update {bar_name} for NPC")

        if change > 0:
            bar.increase(change)
        else:
            bar.decrease(abs(change))

    def give_item(self, item_id: str, receiver_inventory: Inventory) -> None:
        """
        Transfer an item from NPC to player (or vice versa).
        """
        from backend.model.inventory import Inventory
        for item in self.inventory.items:
            if item.id == item_id:
                self.inventory.remove_item(item)
                receiver_inventory.add_item(item)
                return
        raise ValueError(
            f"{self.id} does not have item 'item_id' in inventory.")

    # def use_ability(self, ability_name: str, state) -> None:
    #     """
    #     Trigger one of this NPC’s special abilities.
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
        return key_npcs + side_npcs

    @classmethod
    def parse_npcs(cls, npc_dicts: List[dict], is_key_npc: bool, floor: int) -> List['NPC']:
        """
        Parse a list of NPC dicts into NPC objects.
        """
        from backend.model.ability import Ability
        from backend.model.traits import CharacterTrait

        npcs = []
        for npc_data in npc_dicts:
            if npc_data.get("floor") != floor:
                continue
            abilities = [Ability(a["name"], a["description"])
                         for a in npc_data.get("abilities", [])]
            npc = NPC(
                id=npc_data["id"],
                background=npc_data.get("background", ""),
                knowledge=npc_data.get("knowledge", ""),
                character_traits=CharacterTrait.get_trait_by_names(
                    [trait.upper() for trait in npc_data.get("traits", [])]),
                abilities=abilities,
                is_key_npc=is_key_npc,
                floor=npc_data.get("floor", None),
            )
            npcs.append(npc)
        return npcs

    @classmethod
    def generate_side_npcs(cls, templates: List[dict], count: int) -> List['NPC']:
        """
        Randomly generate side NPCs based on predefined templates.
        """
        import random
        from backend.model.ability import Ability
        from backend.model.traits import CharacterTrait

        side_npcs = []
        if templates == [] or count == 0:
            return []
        for i in range(count):
            template = random.choice(templates)
            npc_id = f"side_npc_{i}"
            traits = CharacterTrait.get_trait_by_names(
                [trait.upper() for trait in random.sample(template["traits"], k=2)])
            abilities = [Ability(a["name"], a["description"])
                         for a in random.sample(template["abilities"], k=1)]
            npc = NPC(
                id=npc_id,
                background=template.get("background", ""),
                knowledge=template.get("knowledge", ""),
                character_traits=traits,
                abilities=abilities,
                is_key_npc=False,
            )
            side_npcs.append(npc)
        return side_npcs


# test
if __name__ == "__main__":
    # from backend.model.player import Player
    # from backend.model.ability import Healing,Poison
    from backend.utils.random_utils import load_json

    npcs = NPC.load_floor_npcs("NPC.json", 2, 10)

    for npc in npcs:
        print(npc)
        for trait in npc.character_traits:
            print(f"{trait.trait} | {trait.description}")
        print("##" * 50)

    # user = Player(None,[0,0])

    # npc1 = NPC("1","bg","kl",[],[Healing("heal","health_bar increased",5)])

    # npc1.use_ability(npc1.abilities[0],user.health_bar)

    # print(user.health_bar)

    # npc1 = NPC("2","bg","kl",[],[Poison("poison","health_bar decreased",15)])

    # npc1.use_ability(npc1.abilities[0],user.sanity_bar)

    # print(user.sanity_bar)
