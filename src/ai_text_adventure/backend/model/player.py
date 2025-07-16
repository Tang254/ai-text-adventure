from typing import List, Union, Tuple, Literal, Dict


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
        self.status: Dict[Literal["POISONED",
                                  "LOSING_SANITY", "INSANE", "IMPRISONED"], int] = {"HEALTHY": 0}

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

    def apply_poisoned_status(self, poison_dot: int) -> None:
        """
        Apply poison effect to the player.
        """
        if self.status.get("POISONED", None):
            self.status["POISONED"] += poison_dot
            return "Player is suffering from different poisons."
        self.status["POISONED"] = poison_dot
        return "Player is now poisoned."

    def apply_imprisoned_status(self) -> None:
        """
        Apply imprisoned effect to the player.
        """
        if self.status.get("IMPRISONED", None):
            return "Player is already imprisoned."
        self.status["IMPRISONED"] = 0
        return "Player is now imprisoned."

    def remove_poisoned_status(self) -> None:
        """
        Remove poison effect from the player.
        """
        if self.status.get("POISONED", None):
            del self.status["POISONED"]
            return "Player is no longer poisoned."
        return "Player is not poisoned."

    def apply_losing_sanity_status(self, sanity_dot) -> None:
        """
        Apply losing sanity effect to the player.
        """
        if self.status.get("LOSING_SANITY", None):
            return "Player is already losing sanity."
        self.status["LOSING_SANITY"] = sanity_dot
        return "Player is now losing sanity."

    def remove_losing_sanity_status(self) -> None:
        """
        Remove losing sanity effect from the player.
        """
        if self.status.get("LOSING_SANITY", None):
            del self.status["LOSING_SANITY"]
            return "Player is no longer losing sanity."
        return "Player is not losing sanity."

    def apply_insane_status(self) -> None:
        self.status["INSANE"] = 0

    def update_status(self) -> None:
        """
        Check if player is healthy or insane.
        """
        if self.status == {}:
            self.status["HEALTHY"] = 0
            
        if self.health_bar.current <= 0:
            if self.status.get("POISONED", None):
                del self.status["POISONED"]
            self.status["DEAD"] = 0

    def is_dead(self) -> bool:
        """
        Check if player is dead.
        """
        return "DEAD" in self.status

    def is_insane(self) -> bool:
        """
        Check if player is insane.
        """
        return "INSANE" in self.status
    
    def is_imprisoned(self) -> bool:
        """
        Check if player is imprisoned.
        """
        return "IMPRISONED" in self.status

    def update_bars(self) -> None:
        """
        Update based on status effects.
        """
        for status, value in self.status.items():
            if status == "POISONED":
                self.health_bar.decrease(value)
            elif status == "LOSING_SANITY":
                self.sanity_bar.decrease(value)
                print(f"Player sanity decreased by {value}. Current sanity: {self.sanity_bar.current}")
            self.update_status()

    def update_position(self, position: List[Union[List[int], int]]) -> None:
        """
        Update player position
        """
        self.position = position

    def __str__(self):
        status = " | ".join([f"{key}" for key, _ in self.status.items()])
        return f"[PLAYER] \nHEALTH: {self.health_bar} \nSANITY: {self.sanity_bar} \nSTATUS: {status} "
