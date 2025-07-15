from enum import Enum

#update: adding Enum, BarName
class BarName(Enum):
    Health="health"
    Sanity="sanity"
    Trust="trust"
    Anger="anger"

class Bar:
    """
    Generic progress bar (health, sanity, trust, anger, etc.).
    """
    def __init__(self, name: str, max_value: int, current: int = None):
        self.name = name
        self.max = max_value
        self.current = current if current is not None else max_value

    def decrease(self, amount: int) -> int:
        clamped_amount = min(amount, self.current)
        self.current = max(0, self.current - clamped_amount)

        return -clamped_amount

    def increase(self, amount: int) -> None:
        clamped_amount = min(amount, self.max - self.current)
        self.current = min(self.max, self.current + clamped_amount)
        return clamped_amount

    def to_emoji(self) -> str:
        full = "🟥"
        empty = "⬛"
        return full * self.current + empty * (self.max - self.current)

    def __str__(self):
        return f"{self.name}: {self.to_emoji()} ({self.current}/{self.max})"
