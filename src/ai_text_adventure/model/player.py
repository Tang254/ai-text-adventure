from typing import List, Union

class Player:
    """
    The player: tracks health, sanity, inventory, position.
    """
    from ai_text_adventure.model.inventory import Inventory
    from ai_text_adventure.model.bar import Bar

    def __init__(
        self,
        health_bar: Bar,
        sanity_bar: Bar,
        inventory: Inventory,
        position: List[Union[List[int], int]]
    ):
        self.health_bar = health_bar
        self.sanity_bar = sanity_bar
        self.inventory = inventory
        self.position = position          

    def update_bars(self, outcome: dict) -> None:
        """
        Update player bars, e.g. {"health_bar": -2, "sanity_bar": +3}
        """
        from ai_text_adventure.model.bar import Bar
        for bar_name, amount in outcome.items():
            bar = getattr(self, bar_name, None)
            if isinstance(bar, Bar):
                if amount >= 0:
                    bar.increase(amount)
                else:
                    bar.decrease(-amount)
            else:
                raise ValueError(f"{bar_name} is not a valid Bar on Player.")
    
    def move(self, position: List[Union[List[int], int]]) -> None:
        """
        Update player position
        """
        pass
    
    def __str__(self):
        return f"{self.name}: {self.health_bar} {self.sanity_bar}"