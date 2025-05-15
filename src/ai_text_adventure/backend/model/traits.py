import os
from enum import Enum
from typing import List


# class Trait(Enum):
#     LIAR = "Liar"
#     FRAGMENTED = "Fragmented"
#     OPPORTUNIST = "Opportunist"
#     GRIEVING = "Grieving"
#     RIGID = "Rigid"
#     MAD = "Mad"


class CharacterTrait:
    def __init__(self, trait: str, description: str = ""):
        self.trait = trait
        self.description = description

    def get_description(self) -> str:
        return self.description or self.trait.value

    def __str__(self) -> str:
        return f"{self.trait.name} - {self.get_description()}"

    @classmethod
    def load_character_traits(cls) -> List['CharacterTrait']:
        from backend.utils.random_utils import load_json
        traits = []
        traits_data = load_json("trait.json")
        for trait_dict in traits_data:
            try:
                trait_name = trait_dict.get("trait")
                description = trait_dict.get("description", "")
                traits.append(CharacterTrait(trait_name, description))
            except KeyError:
                print(f"Unknown trait name: {trait_dict.get('trait')}")
        return traits

    @classmethod
    def get_trait_by_names(cls, List: [str]) -> List['CharacterTrait']:
        from backend.utils.random_utils import load_json
        traits = []
        traits_data = load_json("trait.json")
        for trait_dict in traits_data:
            try:
                trait_name = trait_dict.get("trait")
                if trait_name not in List:
                    continue
                description = trait_dict.get("description", "")
                traits.append(CharacterTrait(trait_name, description))
            except KeyError:
                print(f"Unknown trait name: {trait_dict.get('trait')}")
        return traits


if __name__ == "__main__":
    from backend.utils.random_utils import load_json
    pass
