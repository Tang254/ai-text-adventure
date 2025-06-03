from typing import List, Union, Tuple


class Player:
    """
    The player: tracks health, sanity, inventory, position.
    """
    from backend.model.inventory import Inventory
    from backend.model.bar import Bar

    def __init__(
        self,
        health_bar: Bar,
        sanity_bar: Bar,
        inventory: Inventory,
        position: Tuple[Union[Tuple[int], int]]
    ):
        self.health_bar = health_bar
        self.sanity_bar = sanity_bar
        self.inventory = inventory
        self.position = position
        self.direction = [-1, 0]

    @classmethod
    def init_at_position(cls, position: Tuple[Union[Tuple[int], int]]) -> 'Player':
        """
        Initialize player position and inventory.
        """
        from backend.model.inventory import Inventory
        from backend.model.bar import Bar
        health_bar = Bar(name="Health", max_value=100, current=100)
        sanity_bar = Bar(name="Sanity", max_value=100, current=100)
        inventory = Inventory()
        pos = position
        return cls(health_bar, sanity_bar, inventory, pos)

    def update_bars(self, outcome: dict) -> None:
        """
        Update player bars, e.g. {"health_bar": -2, "sanity_bar": +3}
        """
        from backend.model.bar import Bar
        for bar_name, amount in outcome.items():
            bar = getattr(self, bar_name, None)
            if isinstance(bar, Bar):
                if amount >= 0:
                    bar.increase(amount)
                else:
                    bar.decrease(-amount)
            else:
                raise ValueError(f"{bar_name} is not a valid Bar on Player.")

    def update_position(self, position: List[Union[List[int], int]]) -> None:
        """
        Update player position
        """
        self.position = position

    def __str__(self):
        return f"[PLAYER] | HEALTH: {self.health_bar} | SANITY: {self.sanity_bar}"
