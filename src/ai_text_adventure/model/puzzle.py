from typing import List, Optional
from ai_text_adventure.model.npc import NPC
from ai_text_adventure.model.player import Player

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
        This method should be overridden in subclasses.
        """
        raise NotImplementedError
    

class PowerPuzzle(Puzzle):
    """
    Puzzle in which the player has to press a button to power an elevator.
    """    
    def validate(self, attempt: dict) -> bool:
        # Check if the player pressed the correct target
        if attempt.get("action") == "press" and attempt.get("target") == self.id:
            self.is_solved = True
            print("The elevator is now powered!")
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
            print(f"[DEBUG] Previous puzzle {self.previous_puzzle.id} not solved.")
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
        print(f"Your trust with {self.npc.id} has increased to {self.npc.trust}.")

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
        if self.npc.trust < self.required_trust:
            # Check if NPC trust level is high enough
            print(f"{self.npc.id} Not enough trust ({self.npc.trust}/{self.required_trust}).")
            return False
        
        # Check if NPC has the reward item
        if not self.npc.inventory.has_item(self.reward):
            print(f"{self.npc.id} I don't have {self.reward}.")
            return False
        
        # Transfer item from NPC to player
        player: Player = attempt.get("player")
        if player:
            self.npc.inventory.remove_item(self.reward)
            player.inventory.add_item(self.reward)
            self.is_solved = True
            print(f"{self.npc.id} Here, take this.")
            return True
        return False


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
        Check sanity of player, you lose if sanity is <= 0
        """
        player: Player = attempt.get("player")
        if player and player.sanity_bar <= self.min_sanity:
            self.is_solved
            print("You have lost all your sanity.")
            return True
        return False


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
        max_time: int = 900
    ):
        super().__init__(id, description, type)
        self.password = password
        self.max_time = max_time

    
    def validate(self, attempt: dict) -> bool:
        game_time: int = attempt.get("game_time", 0)

        # Check if time limit exceeded
        if game_time >= self.max_time:
            print("You have run out of time.")
            return False
        
        # Check if player has learned the password (knowledge flag)
        if not attempt.get("password_knowledge_flag", False):
            print("You don't know the password.")
            return False
        
        # Verify the password
        if attempt.get("password") != self.password:
            print("That's not the right password.")
            return False
        else:
            print("Correct password!")
            self.is_solved = True
            return True
