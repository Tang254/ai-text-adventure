import os
from enum import Enum
from typing import List


class Trait(Enum):
    LIAR = "Liar"
    FRAGMENTED = "Fragmented"
    OPPORTUNIST = "Opportunist"
    GRIEVING = "Grieving"
    RIGID = "Rigid"
    MAD = "Mad"


class CharacterTrait:
    def __init__(self, trait: Trait, description: str = ""):
        self.trait = trait
        self.description = description

    def get_description(self) -> str:
        return self.description or self.trait.value

    def __str__(self) -> str:
        return f"{self.trait.name} - {self.get_description()}"


def load_character_traits(traits_data: List[dict]) -> List[CharacterTrait]:
    traits = []
    for trait_dict in traits_data:
        try:
            trait_name = trait_dict.get("trait")
            description = trait_dict.get("description", "")
            trait_enum = Trait[trait_name.upper()]
            traits.append(CharacterTrait(trait_enum, description))
        except KeyError:
            print(f"Unknown trait name: {trait_dict.get('trait')}")
    return traits


if __name__ == "__main__":
    from ai_text_adventure.utils.random_utils import load_json

    traits_raw = load_json("trait.json")
    character_traits = load_character_traits(traits_raw)

    for character_trait in character_traits:
        print(character_trait)
 