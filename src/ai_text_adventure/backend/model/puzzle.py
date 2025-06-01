from typing import Optional, Dict, List
from ai_text_adventure.backend.model.npc import NPC
from ai_text_adventure.backend.model.player import Player
from ai_text_adventure.backend.model.item import Item
from ai_text_adventure.backend.model.unlockable import Unlockable
from pathlib import Path
import time
import json


class Puzzle:
    """
    Abstract base class for all puzzle types
    """

    def __init__(self, id: str, description: str, type: str):
        self.id = id
        self.description = description
        self.type = type
        self.is_solved = False
    
    # Enables comparison between puzzle instances using ==
    # First checks if other is an instance of Puzzle 
    # Two puzzles are considered equal if their IDs match
    def __eq__(self, other):
        return isinstance(other, Puzzle) and self.id == other.id

    # Hash based on the puzzle ID
    def __hash__(self):
        return hash(self.id)


    def validate(self, attempt: dict) -> bool:
        """
        Validate the player's attempt (e.g., answers, codes, item usage).
        This method should be overwritten in subclasses.
        """
        raise NotImplementedError




class PowerPuzzle(Puzzle):
    """
    This puzzle requires the player to solve two sequential steps:
    1. Move an obstacle away from a forbidden position (e.g., (x,y) blocking the power box).
    2. Activate the power box.

    The validate() method checks these steps in order using the current state of relevant Item objects.

    How it works:
    - The game manages Item objects such as 'obstacle' and 'power_box', each with attributes like position (tuple) and activated (bool).
    - Whenever the player performs an action (e.g., moving the obstacle or activating the power box), the game updates the corresponding Item objects.
    - The game then calls validate(), passing a dictionary (attempt) containing the current Item objects:
        attempt = {
            'obstacle': items['obstacle'],
            'power_box': items['power_box']
        }
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        # Conditions that must be met (e.g., whether the power box is activated).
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
        The attempt dict should contain:
            'obstacle_position': not in (x, y),
            'power_box_activated': True/False,
        """

        obstacle = attempt.get("obstacle")
        power_box = attempt.get("power_box")

        # Check if obstacle is not in a forbidden position
        if self.current_step == 0:
            # If the obstacle is no longer in a forbidden position, proceed to the next step.
            if obstacle.position not in self.forbidden_positions:
                # Advance to the next step
                self.current_step = 1 
            else:
                # Obstacle still in a forbidden position (in front of the power box)
                return False
    
        # Check if power box is activated
        if self.current_step == 1:
            # Compares whether the status of the power box in the attempt matches the required status.
            # If yes, the puzzle is marked as solved and True is returned.
            if power_box.activated == self.required_objects.get("power_box_activated"):
                self.is_solved = True
                # Puzzle solved
                return True
            else:
                # Power box not activated
                return False

        return self.is_solved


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
        requirements: list,
        npc: NPC,
        reward: str,        #reward could be an item or trust
        previous_puzzle: Optional['ItemExchangePuzzle'] = None, 
        trust_reward: int = 30,  #if not set otherwise
        anger_penalty: int = 10

    ):
        super().__init__(id, description, type)
        # Stores the passed values as instance attributes so they can be used later in methods.
        self.requirements = requirements
        self.npc = npc
        self.reward = reward
        self.previous_puzzle = previous_puzzle
        self.trust_reward = trust_reward
        self.anger_penalty = anger_penalty

    def validate(self, attempt: dict) -> bool:
        # If there is a previous puzzle, check if it is solved first
        if self.previous_puzzle and not self.previous_puzzle.is_solved:
            return False

        # Get the item from the player's attempt and check if it is actually an Item object
        # Returns False if not, to prevent errors
        item = attempt.get("item")
        if not isinstance(item, Item):
            return False

        # Check if the item ID is in the list of required items
        if item.id in self.requirements:
            # Correct item given
            self.correct_item_given(item)
            self.is_solved = True
            return True
        else:
            # Wrong item given
            self.wrong_item_given(item)
            return False

    def correct_item_given(self, item: str):
        """
        Handle the case when the correct item is given.
        Increases trust and rewards the player.
        """
        # Increases the NPC's trust by the value trust_reward
        self.npc.trust.increase(self.trust_reward)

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
        # Increases the NPC's anger by the value anger_penalty
        self.npc.anger.increase(self.anger_penalty) 

        print(f"Why would I need {item}.")
        print(f"The anger of {self.npc.id} has increased to {self.npc.anger}.")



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
        # Reference to the NPC that the player has to gain trust with
        npc: NPC, 
        trust_rewards: dict,
        # Optional exit unlockable
        unlock_exit: Unlockable = None,  
        # Optional puzzles that will be solved if this puzzle is solved
        solves_puzzles: List[Puzzle] = None
    ):
        super().__init__(id, description, type)
        # Stores the reference to the relevant NPC
        self.npc = npc
        # Stores the reward the player can receive
        self.reward = trust_rewards
        # Set to save the given rewards
        self.given_rewards = set()
        # Stores the exit unlockable, if any
        self.unlock_exit = unlock_exit
        # Stores the puzzle that will besolved if this puzzle is solved
        self.solves_puzzles = solves_puzzles or []  
    
    def check_reward(self):
        """
        Check whether the player has reached the required trust level for a reward.
        """
        for threshold, reward in self.reward.items():
            if self.npc.trust.current >= threshold and reward not in self.given_rewards:
                # If the player has reached the required trust level and has not received the reward yet
                self.given_rewards.add(reward)
                if reward == "open_exit" and self.unlock_exit:
                    self.unlock_exit.unlock()
                    for puzzle in self.solves_puzzles:
                        if isinstance(puzzle, TimerPuzzle):
                            # Check if the timer puzzle is still valid
                            puzzle.check_status()  
                            # If the timer puzzle has not failed, mark it as solved
                            if not puzzle.has_failed:
                                puzzle.is_solved = True
                                print("The exit has been opened!")
                            else:
                                print("The time is up, the exit cannot be opened.")
                        else:
                            puzzle.is_solved = True
                else:
                    print(f"You received: {reward}")
    

    def validate(self, attempt: dict) -> bool:
        # Check if NPC trust level is high enough
        if self.npc.trust.current >= max(self.trust_rewards):
            self.is_solved = True
            return True
        return False


class SanityPuzzle(Puzzle):
    """
    Puzzle that triggers when player's sanity drops to a minimum threshold.
    When sanity <= 0, the player starts with self-conversation (not implemented here).
    Should be checked frequently during gameplay.
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        # Reference to the Player instance
        player: Player,
        min_sanity: int = 0
    ):
        super().__init__(id, description, type)
        self.player = player
        # Stores the minimum sanity value at which the puzzle triggers
        self.min_sanity = min_sanity

    def validate(self, attempt: dict) -> bool:
        """
        Check whether the player's sanity is below the minimum threshold.
        """
        # Checks if the player's sanity is less than or equal to the minimum value
        self.is_solved = self.player.sanity_bar <= self.min_sanity
        # Returns True if self-conversation should be triggered
        return self.is_solved
        


class PasswordPuzzle(Puzzle):
    """ 
    Puzzle in which the player has to enter a password to solve it.
    The player has a limited time to enter the password and a limited number of attempts (in this case 3).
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
        # The correct password  
        self.password = password
         # Time limit in seconds
        self.max_time = max_time
        # Maximum allowed failed attempts
        self.max_attempts = max_attempts
        # Counts current failed attempts
        self.attempt_count = 0
        # Flag to indicate if the player has failed the puzzle
        self.has_failed = False 

    def validate(self, attempt: dict) -> bool:
        # Gets the current game time (default: 0)
        game_time = attempt.get("time", 0)

        # Prüft, ob das Puzzle bereits fehlgeschlagen oder gelöst wurde
        if self.has_failed or self.is_solved:
            return False
        
        # Checks if the puzzle has already failed or been solved
        if game_time > self.max_time:
            self.has_failed = True
            return False
        
        # Check if the password is correct
        if attempt.get("password") == self.password:
            self.is_solved = True
            return True
        else:
             # Increases the failed attempt counter by 1
            self.attempt_count += 1
            # Check if the player has exceeded the maximum attempts
            if self.attempt_count >= self.max_attempts:
                self.has_failed = True
            # Return False if the password is incorrect
            return False

        

class TimerPuzzle(Puzzle):
    """
    Puzzle that is solved if the player leaves the room before time runs out.
    Timer starts automatically when the room is entered (game start)
    Returns True if the door is opened in time and fails if time runs out
    """

    def __init__(
        self,
        id: str,
        description: str,
        type: str,
        duration: int
    ):
        super().__init__(id, description, type)
        # Total duration of the timer in seconds 
        self.timer_duration = duration
        # Start the timer immediately
        self.timer_start = time.time()  
        # Flag to indicate if the player has failed the puzzle
        self.has_failed = False  
    
    
    def remaining_time(self) -> float:
        """
        Returns remaining time in seconds.
        """
        # Elapsed time since timer start
        elapsed_time = time.time() - self.timer_start
        # Remaining time (never negative)
        return max(self.timer_duration - elapsed_time, 0)

    def remaining_time_str(self) -> str:
        """
        Returns the remaining time as a formatted string for the player in MM:SS format.
        """
        seconds = int(self.remaining_time())
        minutes, seconds = divmod(seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def check_status(self) -> None:
        """
        Check if the timer has expired.
        Should be called regularly by the main game loop (e.g., every second).
        Updates the puzzle status automatically.
        """
        if self.remaining_time() <= 0 and not self.is_solved:
            self.has_failed = True

    
    def validate(self, attempt: dict) -> bool:
        """
        Validate the player's attempt based on the remaining time.
        attempt = {
            'exit_triggered': True/False  # Set by the game when the player tries to exit
        }
        """
        # Check if the puzzle has been solved (e.g. by trust puzzle)
        if self.is_solved:
            return True

        # Updates the timer status
        self.check_status() 

        # Time is up, puzzle failed
        if self.has_failed:
            return False
        
        # Timer is still running, player did not try to leave
        return False
        

def load_puzzles(filename: str, npc_registry: Dict[str, NPC]) -> Dict[str, Puzzle]:
    """
    Load all puzzles from a JSON file and link them to NPCs.
    This function should be called at the start of the game.
    """
    abs_path = Path(__file__).parent.parent / "resources" / filename
    with open(abs_path, "r", encoding="utf-8") as f:
        raw_puzzles = json.load(f)

    puzzles = {}

    # 1. Create puzzle objects (without previous_puzzle references)
    for p in raw_puzzles:
        p_type = p["type"]

        if p_type == "power":
            puzzle = PowerPuzzle(
                id=p["id"],
                description=p["description"],
                type=p["type"],
                required_objects=p.get("required_objects", {}),
                forbidden_positions=p.get("forbidden_positions", [])
            )

        elif p_type == "item_exchange":
            puzzle = ItemExchangePuzzle(
                id=p["id"],
                description=p["description"],
                type=p["type"],
                requirements=p("requirements", []),
                npc=npc_registry[p["npc"]],
                reward=p.get("reward"),
                previous_puzzle=None  # Wird später gesetzt
            )

        elif p_type == "trust":
            puzzle = TrustPuzzle(
                id=p["id"],
                description=p["description"],
                type=p["type"],
                npc=npc_registry[p["npc"]],
                trust_rewards=p.get("reward"),
                required_trust=p.get("required_trust"),
                unlock_target=None,
                solves_puzzles=[]
            )

        elif p_type == "sanity":
            puzzle = SanityPuzzle(
                id=p["id"],
                description=p["description"],
                type=p["type"],
                min_sanity=p.get("min_sanity", 0)
            )
        elif p_type == "password":
            puzzle = PasswordPuzzle(
                id=p["id"],
                description=p["description"],
                type=p["type"],
                password=p.get("password"),
                max_time=p.get("max_time", 900)
            )
        elif p_type == "timer":
            puzzle = TimerPuzzle(
                id=p["id"],
                description=p["description"],
                type=p["type"],
                duration=p.get("duration", 900)
            )
        
        puzzles[p["id"]] = puzzle

    # 2. Set previous_puzzle references
    for p in raw_puzzles:
        if p["type"] == "trust" and "solves_puzzles" in p:
            # get the current puzzle object
            current = puzzles[p["id"]]
            # go through the list of puzzle IDs that this puzzle solves
            for puzzle_id in p["solves_puzzles"]:
                # If the puzzle ID exists in the puzzles dictionary, append it to the solves_puzzles list
                if puzzle_id in puzzles:
                    current.solves_puzzles.append(puzzles[puzzle_id])

    for p in raw_puzzles:
        if p["type"] == "item_exchange" and "previous_puzzle" in p:
            # get the current puzzle object and the previous puzzle object
            current = puzzles[p["id"]]
            previous = puzzles[p["previous_puzzle"]]
            # Set the previous_puzzle reference in the current puzzle
            if isinstance(current, ItemExchangePuzzle):
                current.previous_puzzle = previous

    return puzzles
        
    