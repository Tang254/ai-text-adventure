from typing import List, Optional
from backend.model.npc import NPC
from backend.model.player import Player
import time


class Puzzle:
    """
    Abstract base class for all puzzle types
    """

    def __init__(self, id: str, description: str, type: str):
        self.id = id
        self.description = description
        self.type = type
        self.is_solved = False

    # attempt-Dict ist die maschinenlesbare Version der Spielereingabe
    def validate(self, attempt: dict) -> bool:
        """
        Validate the player's attempt (e.g., answers, codes, item usage).
        This method should be overwritten in subclasses.
        """
        raise NotImplementedError


# Idea: The player has to move a block to a specific location, behind the block is a power box
# The player has to press a button to power the elevator or switch on the button
# There might be a red led next to the button, which will turn green when the elevator is powered

class PowerPuzzle(Puzzle):
    """
    Puzzle in which the player has to move a block to a specific location, 
    activate a power box, and then press a button to power an elevator.
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        required_objects: dict,
        forbidden_positions = None
    ):
        super().__init__(id, description, type)
        self.required_objects = required_objects
        self.forbidden_positions = forbidden_positions if forbidden_positions is not None else []
        self.current_step = 0


    def validate(self, attempt: dict) -> bool:
        """
        Checks if all required conditions are met in the player's attempt.
        attempt: {
            'block_position': (x, y),
            'power_box_activated': True/False
            'button_pressed': True/False,
        }
        """
        # Check if block is not before power box
        if self.current_step == 0:
            block_position = attempt.get("block_position") 
            if block_position not in self.forbidden_positions:
                # Nächsten Schritt aktivieren
                self.current_step = 1 
            return False
    
        # Check if power box is activated
        if self.current_step == 1:
            power_box_activated = attempt.get("power_box_activated") == self.required_objects.get("power_box_activated")
            if power_box_activated:
                # Nächsten Schritt aktivieren
                self.current_step = 2
            return False

        # Check if button is pressed
        if self.current_step == 2:
            # Check if the button is pressed
            button_pressed = attempt.get("button_pressed") == self.required_objects.get("button_pressed")

            self.is_solved = button_pressed
            return self.is_solved
        
        return False


class ItemExchangePuzzle(Puzzle):
    """ 
    Puzzle in which the player has to give an item to an NPC and receives a reward.
    Reward could be trust or an item.
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        requirements: List[str],
        npc: NPC,
        reward: str,
        previous_puzzle: Optional['ItemExchangePuzzle'] = None
    ):
        super().__init__(id, description, type)
        self.requirements = requirements
        self.npc = npc
        self.reward = reward
        self.previous_puzzle = previous_puzzle

    def validate(self, attempt: dict) -> bool:
        # Check if the previous puzzle (if any) is solved
        if self.previous_puzzle and not self.previous_puzzle.is_solved:
            print(
                f"[DEBUG] Previous puzzle {self.previous_puzzle.id} not solved.")
            return False

        item = attempt.get("item")
        if item in self.requirements:
            # Correct item given
            self.correct_item_given(item)
            return True
        else:
            # Wrong item given
            self.wrong_item_given(item)
            return False

    def correct_item_given(self, item: str):
        """
        Handle the case when the correct item is given.
        Gain trust, puts the item in the NPC's inventory, and gives a reward.
        """
        self.npc.inventory.add_item(item)
        # Reward trust
        self.npc.trust = min(100, self.npc.trust + 30)
        self.is_solved = True

        print(f"Thank you for the {item}!")
        print(
            f"Your trust with {self.npc.id} has increased to {self.npc.trust}.")

        # Reward item
        if self.reward != "trust":
            print(f"You received: {self.reward}")

    def wrong_item_given(self, item: str):
        """
        Handle the case when the wrong item is given.
        Increase anger.
        """
        # Reward anger
        self.npc.anger = min(100, self.npc.anger + 30)

        print(f"Why would I need {item}.")
        print(f"The anger of {self.npc.id} has increased to {self.npc.anger}.")

        if self.npc.anger >= 100:
            print(f"Seems like you will stay in this facility forever.")


class TrustPuzzle(Puzzle):
    """ 
    Puzzle in which the player has to gain trust from an NPC and 
    receives an item reward if certain threshold is passed.
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        npc: NPC,
        reward: str,
        required_trust: int
    ):
        super().__init__(id, description, type)
        self.npc = npc
        self.reward = reward
        self.required_trust = required_trust

    def validate(self, attempt: dict) -> bool:
        # Check if NPC trust level is high enough
        if self.npc.trust < self.required_trust:
            return False

        # Check if NPC has the reward item
        if not self.npc.inventory.has_item(self.reward):
            return False

        self.is_solved = True
        return self.is_solved


class SanityPuzzle(Puzzle):
    """
    Puzzle that triggers when player's sanity drops to a minimum threshold.
    When sanity <= 0, the player loses.
    Should be checked frequently during gameplay.
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        min_sanity: int = 0
    ):
        super().__init__(id, description, type)
        self.min_sanity = min_sanity

    def validate(self, attempt: dict) -> bool:
        """
        Check whether the player's sanity is below the minimum threshold.
        """
        player: Player = attempt.get("player")
        if not player:
            return False
    
        self.is_solved = player.sanity_bar <= self.min_sanity
        return self.is_solved


class PasswordPuzzle(Puzzle):
    """ 
    Puzzle in which the player has to enter a password to solve it.
    The password is only known to the player if they have a flag set.
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        password: str,
        max_time: int = 900,
        max_attempts: int = 3
    ):
        super().__init__(id, description, type)
        self.password = password
        self.max_time = max_time
        self.max_attempts = max_attempts
        self.attempt_count = 0
        self.has_failed = False # Flag to indicate if the player has failed the puzzle

    def validate(self, attempt: dict) -> bool:
        game_time: int = attempt.get("game_time", 0)

        # Check if time limit exceeded
        if self.has_failed or self.is_solved:
            return False
        
        # Check if the player has exceeded the maximum time
        if attempt.get("time") > self.max_time:
            self.has_failed = True
            return False
        
        self.attempt_count += 1

        # Check if the player has exceeded the maximum attempts
        if self.attempt_count > self.max_attempts:
            self.has_failed = True
            return False
        
        # Check if the password is correct
        if attempt.get("password") == self.password:
            self.is_solved = True
            return True
        else:
            # Incorrect password
            print(f"Incorrect password. You have {self.max_attempts - self.attempt_count} attempts left.")
            return False
        

class TimerPuzzle(Puzzle):
    """
    Puzzle das erfolgreich ist, wenn der Spieler den Raum vor Zeitablauf verlässt.
    - Wird bei Raum-Betreten automatisch gestartet
    - Gibt True zurück, wenn Tür geöffnet wird
    - Scheitert bei Zeitüberschreitung
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        duration: int
    ):
        super().__init__(id, description, type)
        self.timer_duration = duration
        self.timer_start = time.time()  # Start the timer immediately
        self.has_failed = False  # Flag to indicate if the player has failed the puzzle
    
    
    def remaining_time(self) -> float:
        """
        Returns remaining time in seconds.
        """
        elapsed_time = time.time() - self.timer_start
        return max(self.timer_duration - elapsed_time, 0)

    def remaining_time_str(self) -> str:
        """
        Returns the remaining time as a formatted string.
        """
        seconds = int(self.remaining_time())
        minutes, seconds = divmod(seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def validate(self, attempt: dict) -> bool:
        """
        Validate the player's attempt based on the remaining time.
        attempt = {
            'exit_triggered': True/False  # Muss vom Spiel gesetzt werden
        }
        """
        if self.is_solved or self.has_failed:
            return False
        
        if attempt.get("exit_triggered", False):
            self.is_solved = True
            return self.is_solved
        
        # Check if the player has exceeded the maximum time
        if self.remaining_time() <= 0:
            self.has_failed = True
            return False
        
        return False
        

        
    