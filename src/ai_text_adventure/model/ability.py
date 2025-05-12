from typing import Callable,List

class Ability:
    """
    Base for NPC abilities (healing, poisoning, mimicry, etc.).
    """
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description


### Just defined logic for the abilities, these will be used higher up in the code
### to call the logic of the ability when needed. and add type checking to the logic
class Healing(Ability):
    def __init__(self, name: str, description: str, heal_power: int):
        super().__init__(name, description)
        self.heal_power = heal_power
    @property
    def logic(self) -> Callable:
        def heal(player_health: int) -> int:
            return min(player_health + self.heal_power, 100)
        return heal


class Poison(Ability):
    def __init__(self, name: str, description: str, dot: int):
        super().__init__(name, description)
        self.dot = dot
    @property
    def logic(self) -> Callable:
        def poison(player_health: int) -> int:
            return max(player_health - self.dot, 0)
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
        def attack(player_health: int) -> int:
            return max(player_health - self.attack_power, 0)
        return attack


class Mimic(Ability):
    def logic(self) -> Callable:
        def mimic(new_appearance: str) -> str:
            ## TODO: Implement the logic to change the NPC's appearance
            ## using llm maybe ?
            return new_appearance
        return mimic
