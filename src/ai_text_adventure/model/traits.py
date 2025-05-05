from enum import Enum


class Trait(Enum):
    LIAR = "Liar"
    FRAGMENTED = "Fragmented"
    OPPORTUNIST = "Opportunist"
    GRIEVING = "Grieving"
    RIGID = "Rigid"
    MAD = "Mad"


class CharacterTrait:
    """
    Wraps a Trait with an optional custom description.
    """
    def __init__(self, trait: Trait, description: str = ""):
        self.trait = trait
        self.description = description

    def get_description(self) -> str:
        return self.description or self.trait.value