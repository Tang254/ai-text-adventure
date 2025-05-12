from typing import List


class Bar:
    """
    Generic progress bar (health, sanity).
    """
    def __init__(self, max_value: int):
        self.max = max_value
        self.current = max_value

    def decrease(self, amount: int) -> None:
        """Subtract from current, floor at 0"""
        pass

    def increase(self, amount: int) -> None:
        """Add to current, capped at max"""
        pass

    def to_emoji(self) -> str:
        """Render current/max as a string of emojis."""
        pass


class Player:
    """
    The player: tracks health, sanity, inventory, position.
    """
    from ai_text_adventure.model.inventory import Inventory

    def __init__(
        self,
        health_bar: Bar,
        sanity_bar: Bar,
        inventory: Inventory,
        position: List[int],
    ):
        self.health_bar = health_bar
        self.sanity_bar = sanity_bar
        self.inventory = inventory
        self.position = position           # e.g. [floor_idx, room_id] didnt decide yet
