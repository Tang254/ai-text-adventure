from ai_text_adventure.core.gamestate import GameState


class Ability:
    """
    Base for NPC abilities (healing, poisoning, mimicry, etc.).
    """
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    def check_condition(self, state: GameState) -> bool:
        """
        Whether this ability is currently usable.
        """
        return True

    def use(self, state: GameState) -> None:
        """
        Apply this ability’s effect to the game state.
        """
        raise NotImplementedError


class Healing(Ability):
    def use(self, state: GameState) -> None:
        # TODO: e.g. state.player.health_bar.increase(...)
        pass


class Poison(Ability):
    def use(self, state: GameState) -> None:
        pass


class FacilityControl(Ability):
    def use(self, state: GameState) -> None:
        pass


class Attack(Ability):
    def use(self, state: GameState) -> None:
        pass


class Mimic(Ability):
    def use(self, state: GameState) -> None:
        pass