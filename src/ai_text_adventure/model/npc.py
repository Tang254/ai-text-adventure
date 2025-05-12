from typing import List, Union
from ai_text_adventure.model.traits import CharacterTrait,Trait
from ai_text_adventure.model.bar import Bar, BarName
from ai_text_adventure.model.inventory import Inventory
from ai_text_adventure.model.ability import Ability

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
        self.trust = Bar(name = "Trust", max_value = 100, current = 0)    # scale 0–100
        self.anger = Bar(name = "Anger", max_value = 100, current = 0)    # scale 0–100
        self.position = List[Union[List[int], int]]  # assigned at runtime 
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
        from ai_text_adventure.model.inventory import Inventory
        for item in self.inventory.items:
            if item.id == item_id:
                self.inventory.remove_item(item)
                receiver_inventory.add_item(item)
                return
        raise ValueError(f"{self.id} does not have item 'item_id' in inventory.")

    def use_ability(self, ability_name: str, state) -> None:
        """
        Trigger one of this NPC’s special abilities.
        """
        if ability is None:
            return
        ability.logic(bar)

    def __str__(self):
        return f"{self.id}: {self.trust.current}/{self.anger.current}"

def load_npcs(json_file_path: str) -> List[NPC]:
    """
    Load NPCs from a JSON file, including KeyNPCs and rules for SideNPC generation.
    """
    from ai_text_adventure.utils.random_utils import load_json
    data = load_json(json_file_path, write=False)
    key_npcs = parse_npcs(data.get("key_npcs", []), is_key_npc=True)
    side_npcs = generate_side_npcs(data.get("side_npc_templates", []), count=data.get("side_npc_count", 5))
    return key_npcs + side_npcs


def parse_npcs(npc_dicts: List[dict], is_key_npc: bool) -> List[NPC]:
    """
    Parse a list of NPC dicts into NPC objects.
    """
    from ai_text_adventure.model.ability import Ability
    from ai_text_adventure.model.traits import CharacterTrait,Trait

    npcs = []
    for npc_data in npc_dicts:
        traits = [CharacterTrait(Trait[t.upper()]) for t in npc_data.get("traits", [])]
        abilities = [Ability(a["name"], a["description"]) for a in npc_data.get("abilities", [])]
        npc = NPC(
            id=npc_data["id"],
            background=npc_data.get("background", ""),
            knowledge=npc_data.get("knowledge", ""),
            character_traits=traits,
            abilities=abilities,
            is_key_npc=is_key_npc,
        )
        npcs.append(npc)
    return npcs


def generate_side_npcs(templates: List[dict], count: int) -> List[NPC]:
    """
    Randomly generate side NPCs based on predefined templates.
    """
    import random
    from ai_text_adventure.model.ability import Ability
    from ai_text_adventure.model.traits import CharacterTrait,Trait

    side_npcs = []
    for i in range(count):
        template = random.choice(templates)
        npc_id = f"side_npc_{i}"
        traits = [CharacterTrait(Trait[t.upper()]) for t in random.sample(template["traits_pool"], k=2)]
        abilities = [Ability(a["name"], a["description"]) for a in random.sample(template["abilities_pool"], k=1)]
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

#test 
if __name__ == "__main__":
    #from ai_text_adventure.model.player import Player
    #from ai_text_adventure.model.ability import Healing,Poison
    from ai_text_adventure.utils.random_utils import load_json

    npcs = load_npcs("NPC.json")

    for npc in npcs:
        print(npc)

    # user = Player(None,[0,0])   

    # npc1 = NPC("1","bg","kl",[],[Healing("heal","health_bar increased",5)])

    # npc1.use_ability(npc1.abilities[0],user.health_bar)    

    # print(user.health_bar)

    # npc1 = NPC("2","bg","kl",[],[Poison("poison","health_bar decreased",15)])

    # npc1.use_ability(npc1.abilities[0],user.sanity_bar) 

    # print(user.sanity_bar)