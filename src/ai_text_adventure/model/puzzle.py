class Puzzle:
    """
    Abstract puzzle: Dont know what puzzles we want
    """
    def __init__(self, id: str, description: str):
        self.id = id
        self.description = description
        self.is_solved = False

    def validate(self, attempt: dict) -> bool:
        """
        Check the player’s attempt (could be answers, code, item usage…).
        """
        raise NotImplementedError