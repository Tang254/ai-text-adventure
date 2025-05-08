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
    """Puzzles are defined in a JSON file, which contains all the relevant information such as the type, 
    description, and required parameters. 
    create_puzzle function reads the JSON data and creates the appropriate Python object based on the puzzle's type.
    load_puzzles function then loads and instantiates all the puzzle objects from the JSON file. 
    Puzzles can be solved using the validate method.

    The progress (is_solved status) can be saved as JSON as well -> game state persists between sessions."""