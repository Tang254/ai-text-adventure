from typing import Callable, List
from backend.model.player import Player


class Ability:
    """
    Base for NPC abilities (healing, poisoning, mimicry, etc.).
    """

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    def __str__(self):
        return f"{self.name} - {self.description}"

# Just defined logic for the abilities, these will be used higher up in the code
# to call the logic of the ability when needed. and add type checking to the logic


class Healing(Ability):
    def __init__(self, name: str, description: str, heal_power: int):
        super().__init__(name, description)
        self.heal_power = heal_power

    @property
    def logic(self) -> Callable:
        # update: direct effect on bar
        def heal(player: Player) -> None:
            player.health_bar.increase(self.heal_power)
        return heal


class Poison(Ability):
    def __init__(self, name: str, description: str, dot: int):
        super().__init__(name, description)
        self.dot = dot

    @property
    def logic(self) -> Callable:
        # update: direct effect on bar
        def poison(player: Player) -> None:
            player.apply_poisoned_status(self.dot)
        return poison


class FacilityControl(Ability):
    def __init__(self, name: str, description: str, unlockable_ids: List[str]):
        super().__init__(name, description)
        self.unlockable_ids = unlockable_ids

    @property
    def logic(self) -> Callable:
        def control(id_to_unlock: str) -> int:
            pass
        return control


class Attack(Ability):
    def __init__(self, name: str, description: str, attack_power: int):
        super().__init__(name, description)
        self.attack_power = attack_power

    def logic(self) -> Callable:
        def attack(player: Player) -> int:
            player.health_bar.decrease(self.attack_power)
        return attack


class Mimic(Ability):
    def logic(self) -> Callable:
        def mimic(new_appearance: str) -> str:
            # TODO: Implement the logic to change the NPC's appearance
            # using llm maybe ?
            return new_appearance
        return mimic
