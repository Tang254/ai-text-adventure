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
        self.name = trait
        self.description = description

    def __str__(self) -> str:
        return f"{self.name} - {self.description}"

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
    def get_trait_by_names(cls, trait_names: List[str]) -> List['CharacterTrait']:
        """
        Get CharacterTrait objects by their names.
        
        Parameters:
            trait_names (List[str]): List of trait names to look for
            
        Returns:
            List[CharacterTrait]: List of CharacterTrait objects matching the names
        """
        from backend.utils.random_utils import load_json
        traits = []
        traits_data = load_json("trait.json")
        
        # Print for debugging
        print(f"Looking for traits: {trait_names}")
        print(f"Available traits in trait.json: {[t.get('trait') for t in traits_data]}")
        
        for trait_dict in traits_data:
            try:
                trait_name = trait_dict.get("trait")
                # Check if this trait's name (converted to uppercase) is in our list of uppercase trait names
                if trait_name.upper() in [name.upper() for name in trait_names]:
                    description = trait_dict.get("description", "")
                    traits.append(CharacterTrait(trait_name, description))
            except KeyError:
                print(f"Unknown trait name: {trait_dict.get('trait')}")
        
        # Print what we found
        print(f"Found traits: {[t.name for t in traits]}")
        
        return traits

    # def get_trait_by_names(cls, List: [str]) -> List['CharacterTrait']:
    #     from backend.utils.random_utils import load_json
    #     traits = []
    #     traits_data = load_json("trait.json")
    #     for trait_dict in traits_data:
    #         try:
    #             trait_name = trait_dict.get("trait")
    #             if trait_name not in List:
    #                 continue
    #             description = trait_dict.get("description", "")
    #             traits.append(CharacterTrait(trait_name, description))
    #         except KeyError:
    #             print(f"Unknown trait name: {trait_dict.get('trait')}")
    #     return traits


if __name__ == "__main__":
    from backend.utils.random_utils import load_json
    pass
