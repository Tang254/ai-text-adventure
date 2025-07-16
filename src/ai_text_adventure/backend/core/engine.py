from backend.core.gamestate import GameState
from backend.ai.dialogue_manager import DialogueManager
from backend.ai.function_handler import FunctionCallHandler
from backend.ai.chat_client import ChatClient, ChatMessage
from backend.ai.agents import NPCAgent, EnvironmentAgent, SanityEvaluator, EndingAgent, TagTrackerAgent
from backend.ai.context import Context
from typing import Dict, Any, List
from backend.model.unlockable import ElevatorLink
from backend.model.room import Cell, ItemNotFound, ItemNotMovable
from backend.model.room import Corridor
from backend.model.unlockable import ElevatorLink, Door
from backend.utils.random_utils import get_direction_vector, get_direction, visualize_player_bars, visualize_npc_bars, matches_solve_pattern, visualize_map_blocks
from backend.model.item import get_item
from backend.model.npc import MimicNPC
from backend.model.events import Event
from backend.ai.generate_npc import generate_mimic_response
from backend.ai.context import Context
from backend.model.puzzle import SanityPuzzle
from backend.model.ability import Healing, Poison, Attack
import traceback
import os
import random

from typing import List, Dict, Any, Tuple, Union, Optional
import numpy as np
import os
import pickle


class GameEngine:
    """
    The main game loop and input router.
    """

    def __init__(
        self,
        state: GameState,
        dialogue: DialogueManager,
        fn_handler: FunctionCallHandler,
        env_agent: EnvironmentAgent,
        npc_fn_handler: FunctionCallHandler,
        context: Context
    ):
        self.state = state
        self.dialogue = dialogue
        self.fn_handler = fn_handler
        self.in_dialogue = {"npc_id": None}
        self.env_agent = env_agent

        self.npc_fn_handler = npc_fn_handler

        self.dialogue_history = {"chat": [], "map": None, "profiles": None}

        # Create a shared ChatClient for the sanity evaluator
        shared_client = ChatClient(
            model="gpt-4o-mini", temperature=0.3, max_tokens=256)
        self.sanity_evaluator = SanityEvaluator(client=shared_client)
        # Track items that have already affected sanity to prevent duplicate effects
        self.sanity_affected_items = set()

        # Instantiate EndingAgent with shared client and default system prompt
        self.ending_agent = EndingAgent(shared_client)
        self.tag_agent = TagTrackerAgent(shared_client)

        # F3 password management
        self.f3_password = "CZ-7219-OMEGA"
        self.f3_password_given = True

        # temp last response for re-fetching
        self.last_response = None

        self.game_finished = False


    ### Initialization ###

    @classmethod
    def initialize(cls, save_file: Optional[str] = None) -> 'GameEngine':
        """
        Load the game state and initialize the game engine.
        """
        from backend.ai.persona import Persona
        if save_file:
            # Load the game state from a file
            engine = GameEngine.load_from(save_file=save_file)
            return engine
        else:
            state = GameState.new()
            
            fn_handler = FunctionCallHandler()
            npc_fn_handler = FunctionCallHandler()

            dialogue = DialogueManager.load_all(state.map.npcs, npc_fn_handler)

            # an environment‐focused agent
            env_agent = EnvironmentAgent(fn_handler, state.player)

            engine = cls(state, dialogue, fn_handler,
                        env_agent, npc_fn_handler, Context())


            engine.register_game_functions()
            engine.register_npc_functions()
            engine.place_player(dialogue.find_agent("npc_drEliasVire").persona.npc.position)


            return engine
        
    

    ### Game State Management ###

    

    def update_chat_history(self, response, role, profiles, map_render):
            self.dialogue_history["chat"].append({"response": response, "role": role})
            self.dialogue_history["profiles"] = profiles
            self.dialogue_history["map"] = map_render



    @classmethod
    def list_saved_games(cls) -> List[str]:
        """
        List all saved game files in the `saved_games` directory.
        """
        try:
            save_dir = "saved_games"
            if not os.path.exists(save_dir):
                return []
            return [f for f in os.listdir(save_dir) if f.endswith('.pkl')]
        except Exception as e:
            print(f"Failed to list saved games: {e}")
            return []
        
    @classmethod
    def load_from(self, save_file: str) -> bool:
        """
        Load GameState from JSON files under `data_dir` (maps, NPC templates).
        """
        # TODO: read JSON, instantiate Player and GameMap -> We have to decide first on how to structure our json file
        try:
            save_path = os.path.join("saved_games", save_file)
            with open(save_path, "rb") as f:
                game_state = pickle.load(f)
            print(f"GameState loaded from {save_file}")
            return game_state
        except Exception as e:
            print(f"Failed to load GameState: {e}")
            raise

    def save_to(self, save_file: str) -> bool:
        """
        Persist current GameState back to files (for quick saves or debugging).
        """
        try:
            os.makedirs("saved_games", exist_ok=True)
            save_path = os.path.join("saved_games", save_file)
            with open(save_path, "wb") as f:
                pickle.dump(self, f)
            print(f"GameState saved to {save_file}")
            return True
        except Exception as e:
            print(f"Failed to save GameState: {e}")
            return False
        
        ## for testing purposes
        def try_pickle(obj):
                try:
                    pickle.dumps(obj)
                    print("✅ Pickled successfully")
                except Exception as e:
                    print(f"❌ Failed to pickle: {e}")
                    for k, v in obj.__dict__.items():
                        try:
                            pickle.dumps(v)
                        except Exception as inner_e:
                            print(f"  🔍 Cannot pickle attribute '{k}': {type(v)} → {inner_e}")

        

    ### Function Call registering ###
    def register_game_functions(self) -> None:
        """
        Expose hard-coded game-logic functions to the LLM via the FunctionCallHandler.
        """
        # movement & vision
        self.fn_handler.register("move_to", self.move_to)
        self.fn_handler.register("describe_fov", self.get_player_fov)

        # entering / exiting dialogue
        self.fn_handler.register("enter_dialogue", self.enter_dialogue)

        # item interactions
        self.fn_handler.register("inspect_item", self.inspect_item)
        self.fn_handler.register("pick_up_item", self.pick_up_item)
        self.fn_handler.register("give_items_to_npc", self.give_items_to_npc)
        # inventory
        self.fn_handler.register("describe_inventory", self.describe_inventory)

    def register_npc_functions(self):
        self.npc_fn_handler.register("describe_fov", self.get_player_fov)
        self.npc_fn_handler.register("exit_dialogue", self.exit_dialogue)
        self.npc_fn_handler.register("heal_player", self.heal_player)
        self.npc_fn_handler.register("poison_player", self.poison_player)
        self.npc_fn_handler.register("attack_player", self.attack_player)

        self.npc_fn_handler.register(
            "give_item_to_player", self.give_item_to_player)
        self.npc_fn_handler.register("give_item_to_player", self.give_item_to_player)
        # self.npc_fn_handler.register("increase_trust", self.increase_trust)
        # self.npc_fn_handler.register("decrease_trust", self.decrease_trust)
        self.npc_fn_handler.register("open_cell_door", self.open_cell_door)

    def collect_tags(self, mode, n_id=None):
        if mode == "NPC" :
            if self.in_dialogue["npc_id"] is not None:
                npc_id = self.in_dialogue["npc_id"]
            elif n_id is not None:
                npc_id = n_id
                
            agent = self.dialogue.find_agent(npc_id)
            context_list = agent.context.get_recent(4)
            self.tag_agent.generate_tags(context_list)

        elif mode == "ENVIRONMENT":
            # Collect tags from the environment agent
            context_list = self.env_agent.operator_context.get_recent(4)
            context_list += self.env_agent.context.get_recent(2)
            self.tag_agent.generate_tags(context_list)
        

    ################################
    ### NARRATOR FUNCTIONS CALLS ###
    ################################

    def describe_inventory(self) -> str:
        """
        Describe the player's inventory.
        """
        print("INVENTORY", self.state.player.inventory.items)
        if not self.state.player.inventory.items:
            return "You have nothing in your inventory."
        items = [
            f"{item.name}: {item.description}" for item in self.state.player.inventory.items]
        return "You have:\n" + "\n".join(items)

    def inspect_item(self, item_id: str) -> str:
        """
        Tell the player about an item in the current room.
        """
        current_cell = self.state.map.get_cell_at_position(
            self.state.player.position)
        item = next((item for item in getattr(
            current_cell, "_items", []) if item.id == item_id), None)
        if item and item.items:
            cell = self.state.map.get_cell_at_position(
                self.state.player.position)
            result = "[EVENT]You look closely and find:\n"
            result += "\n".join([f"{item.position[0]}.{item.name}:{item.description}"for item in item.items])

            cell.add_items(item.items)
            return result
        
        elif item and not item.items:
            return f"You inspect closely {item.name}, {item.description}."
        else:
            return f"You don't see any such item here."

    def pick_up_item(self, item_id: str) -> str:
        """
        Attempt to pick up an item from the room into inventory.
        Also evaluates the psychological impact on player sanity.
        """
        current_cell = self.state.map.get_cell_at_position(
            self.state.player.position)
       
        item, res = current_cell.take_item(item_id)

        if item:
            self.state.player.inventory.add_item(item)
        elif not item and self.state.player.inventory.has_item(item_id):
            # If the item is already in the inventory, just return a message
            return f"You remember you have {item_id} in your inventory. You check again and find it there."

        # Evaluate sanity impact if this item hasn't been evaluated before
        if item_id not in self.sanity_affected_items:
            item_info = {
                'id': item.id,
                'name': item.name,
                'description': item.description
            }

            sanity_change = self.sanity_evaluator.evaluate_item_interaction(
                item_info=item_info,
                current_sanity=self.state.player.sanity_bar.current
            )

            # Apply sanity change
            if sanity_change != 0:
                self.state.player.sanity_bar.decrease(abs(
                    sanity_change)) if sanity_change < 0 else self.state.player.sanity_bar.increase(sanity_change)

            # Mark this item as evaluated
            self.sanity_affected_items.add(item_id)

            return f"{res} Sanity changed by {sanity_change:+d}"

        return res

    def vector_to_direction(self, target_vector: Tuple[int, int]) -> str:
        return get_direction(target_vector, self.state.player.direction)

    def get_player_fov(self) -> Dict[str, Any]:
        """
        Return the current cell's:

          - description
          - items (by id)
          - npcs (by id)
          - exits: list of { id, locked, description, type }
        """
        print("0")
        # 1) Find the cell object where the player is
        player_pos = self.state.player.position
        print(player_pos)
        cell = self.state.map.get_cell_at_position(player_pos)
        print("1")
        # 2) Core info
        fov = {
            "cell_id": cell.id,
            "description": cell.description or self.state.map.map_dict["floors"][player_pos[1]-1]["description"],
            "items": [{"id": item.id, "name": item.name} for item in getattr(cell, "_items", [])],
            "npcs": [{"id": npc.id, "name": npc.description} for npc in getattr(cell, "_npcs", [])],
            "exits": [],
            "continuations": []
        }
        print("2")
        # 3) Door on this cell?
        door = getattr(cell, "door", None)

        if door:
            connected_cell_pos = self.state.map.get_by_id(
                door.connects_to).position
            fov["exits"].append({
                "id": door.id,
                "locked": door.locked,
                "description": door.description,
                "type": "door",
                "position": self.vector_to_direction(get_direction_vector(connected_cell_pos[0], player_pos[0]))
            })
        print("3")
        # 4) Elevator on this cell?
        if isinstance(cell, ElevatorLink):
            fov["exits"].append({
                "id": cell.id,
                "locked": cell.locked,
                "description": cell.description,
                "type": "elevator"
            })
            print("4")
        # 5) If we're on a corridor, also expose its leads_to exits
        if isinstance(cell, Corridor):
            print("5")
            for target_id in cell.leads_to:
                target = self.state.map.get_by_id(target_id)

                if target_id[0] == 'd':
                    target = self.state.map.get_door(target_id)
                    print(f"Target is: {target}, Target ID is: {target_id}")
                    target_pos = self.state.map.get_by_id(
                        target.room_id).position
                elif target_id[0] == 'e':
                    pass
                else:
                    target_pos = target.position
                # Calculate the direction vector from player to target
                target_direction = self.vector_to_direction(
                    get_direction_vector(player_pos[0], target_pos[0]))

                # print("DIRECTION VECTOR", get_direction_vector(
                #     player_pos[0], target_pos[0]))
                # print("DIRECTION", self.vector_to_direction(
                #     get_direction_vector(player_pos[0], target_pos[0])))

                print("6")
                if isinstance(target, Corridor):
                    fov["continuations"].append({
                        "id": target.id,
                        "description": target.description,
                        "type": "corridor",
                        "position": target_direction
                    })
                elif isinstance(target, ElevatorLink):
                    fov["exits"].append({
                        "id": target.id,
                        "locked": target.locked,
                        "description": target.description,
                        "type": "elevator",
                        "position": target_direction
                    })
                elif isinstance(target, Door):
                    fov["exits"].append({
                        "id": target.id,
                        "locked": target.locked,
                        "description": target.description,
                        "type": "door",
                        "position": target_direction
                    })

        print(f"Current FOV: {fov}")
        return fov


    def move_to(self, unlockable_id: str) -> str:
        """
        Called by the LLM via function_call.
        Returns a status string for the LLM (or for logging).
        """
        print(f"Move to Command with param: {unlockable_id}")
        # 1) Try elevator first
        # elev = next(
        #     (e for e in self.state.map.elevators if e.id == unlockable_id), None)
        # if elev:
        #     # if elev.check_if_unlockable(self.state):
        #     # Check if elevator is locked
        #     if elev.locked:
        #         return "The elevator is locked."

        #     # Unlock the elevator if it was locked
        #     elev.unlock(self.state)
        #     # update position
        #     coords, floor = elev.to_pos
        #     coordinates = []
        #     for coord in coords:
        #         coordinates.append(coord-1)
        #     self.state.player.position = (coordinates, floor)
        #     old_max_floor = self.state.max_floor_reached
            
        #     if(old_max_floor < 3 and int(floor) == 3):
        #         # First time reach f3
        #         self.register_f3_functions()

        #     self.state.max_floor_reached = max(int(old_max_floor), int(floor))



        #     print(f"You step into the elevator and arrive at floor {floor}.")
        #     return f"You step into the elevator and arrive at floor {floor}."
            # else:
            # return "The elevator is locked."

        # 2) Otherwise search for a door on the current cell
        current_cell = self.state.map.get_cell_at_position(
            self.state.player.position)
        door = getattr(current_cell, "door", None)

        if door and door.id == unlockable_id:
            print(f"Found door: {door}, the ID is: {door.id}")
            # if door.check_if_unlockable(self.state):
            #     door.unlock(self.state)
            # move into the room this door leads to
            if not door.locked:
                dest = self.state.map.get_by_id(door.connects_to)
                self.state.player.direction = get_direction_vector(
                    self.state.player.position[0], dest.position[0])
                self.state.player.position = dest.position
                print(dest.position, f"You open the door and enter {dest.id}.")
                return f"You open the door and enter {dest.id}."
            else:
                return "The door is locked."

        if isinstance(current_cell, Corridor) and unlockable_id in current_cell.leads_to:
            print("e")
            dest = self.state.map.get_by_id(unlockable_id)
            if isinstance(dest, Corridor):
                print("f")
                self.state.player.direction = get_direction_vector(
                    self.state.player.position[0], dest.position[0])
                self.state.player.position = dest.position
                return f"You move into corridor {dest.id}."
            elif isinstance(dest, ElevatorLink):
                print("g")
                
                d_coords, d_floor = dest.to_pos # destination
                s_coords, s_floor = dest.from_pos # source
                c_coords, c_floor = self.state.player.position # current

                # Special case: if the player reaches the last elevator
                if d_floor == 100 and self.f3_password_given:
                    event = self.get_event("last_elevator_entered")
                    if not event.triggered:
                        event.triggered = True
                    else:
                        raise ValueError("Custom ending already triggered in game state.")
                    
                    event_string = f"You enter the password at the elevator terminal {self.f3_password} and the elevator opens. You enter it and it ascended to the top floor. The door opened and .."
                    if self.state.endings.get("last_elevator_entered", None):
                        self.state.endings["last_elevator_entered"]["description"] = self.ending_agent.generate_epilogue({"title": "custom_ending", "description": event_string}, self.tag_agent.current_tags, self.state.player)
                    else:
                        raise ValueError("Custom ending not found in game state.")
                    
                    return "CUSTOM ENDING REACHED!" # not shown anyways rather it is fetched from state.
                
                elif d_floor == 100 and not self.f3_password_given:
                    return "You don't know the password for the elevator terminal."

                # Special case: floor 1 custom fail message
                if not dest.is_unlockable(self.state) and s_floor == 1:
                    return "You press the button but no response. The elevator is not working, there must be a way to activate it."
                
                
                # Unlock the elevator if it was locked, floor 2 standard unlock logic is included.
                res = dest.unlock(self.state)

                if c_floor == s_floor:
                    coords, floor = [d_coords[0]-1, d_coords[1]-1], d_floor
                    print("GOING UP")
                elif c_floor == d_floor:
                    target_elevator = self.state.map.get_cell_at_position([[s_coords[0]-1, s_coords[1]-1], s_floor])
                    print("Target Elevator:", target_elevator)
                    connected_corridors = [cor for cor in self.state.map.get_corridors_at_floor(s_floor) if target_elevator.id in cor.leads_to]
                    print("Connected Corridors:", connected_corridors)
                    picked_corridor = random.choice(connected_corridors)
                    print("picked_corridor:", picked_corridor)
                    coords, floor = [picked_corridor.position[0][0], picked_corridor.position[0][1]], picked_corridor.position[1]
                    print("GOING DOWN")
                else:
                    return "You can't use this elevator from here."

                old_max_floor = self.state.max_floor_reached
            
                if(old_max_floor < 3 and int(floor) == 3):
                    # First time reach f3
                    self.register_f3_functions()

                self.state.max_floor_reached = max(int(old_max_floor), int(floor))
                self.state.player.position = [coords, floor]

                return f"{res} .You step into the elevator and arrive at floor {floor}."
            
            elif isinstance(dest, Door):
                # Check if door is locked
                if not dest.is_unlockable(self.state):
                    return "The door is locked. Player doesn't have the key."

                res = dest.unlock(self.state)
                room_id = dest.room_id
                room_obj = self.state.map.get_by_id(room_id)
                coords = room_obj.position
                print(f"Destination Coordinates: {coords}")
                self.state.player.position = coords
                return f"{res} .You step into the room and arrive at cell {dest.id}."

        return f"No exit with id `{unlockable_id}` here."

        
    def enter_dialogue(self, npc_id: str):
        """
        Enter dialogue with a specific NPC.
        """
        print(f"DEBUG: enter_dialogue called with npc_id: {npc_id}")
        print(f"DEBUG: Current in_dialogue state: {self.in_dialogue}")
        
        if self.in_dialogue["npc_id"]:
            # Already in a dialogue
            print(f"DEBUG: Already in dialogue with {self.in_dialogue['npc_id']}")
            return f"You are already talking to: {self.in_dialogue['npc_id']}"

        # check if you have the doll to Ann Vire
        if npc_id == "npc_annVire":
            npc = self.dialogue.find_agent(npc_id).persona.npc
            if not npc.inventory.has_item("doll_mimi") and False:
                print(f"DEBUG: Ann Vire doesn't have doll_mimi, returning special message")
                return "She looks at you with a blank stare, and asks: 'Have you seen mimi?'"

        response, meter_changes = self.dialogue.ask(
            npc_id, "Hi", self.state.player.sanity_bar.current)

        sanity_change = meter_changes.get("sanity_change", 0)
        if sanity_change != 0:
            # Update player's sanity based on the NPC's response
            self.update_sanity(sanity_change)

        self.in_dialogue["npc_id"] = npc_id
        print(f"DEBUG: Set in_dialogue to: {self.in_dialogue}")

        return response

    def give_items_to_npc(self, npc_id: str, item_ids: List[str]) -> str:
        """
        Give items to npc.
        """
        npc = self.dialogue.find_agent(npc_id).persona.npc

        item_exchange_puzzle = self.state.puzzles["girl_puzzle"]
        output = ""
        if npc.id == item_exchange_puzzle.npc.id:
            for item in item_ids:
                if item_exchange_puzzle.check_correct_item(item) and self.state.player.inventory.has_item(item):

                    item_obj = self.state.player.inventory.select_by_id(item)
                    npc.inventory.add_item(item_obj)
                    self.state.player.inventory.remove_item(item_obj)
                    item_exchange_puzzle.apply_trust_reward()
                    output += f"You gave {item_obj.name} to {npc_id}. {npc_id} reacted positively.\n"

                elif not item_exchange_puzzle.check_correct_item(item) and self.state.player.inventory.has_item(item):

                    item_obj = self.state.player.inventory.select_by_id(item)
                    item_exchange_puzzle.apply_anger_penalty()
                    output += f"You offered {item_obj.name} to {npc_id}, but it clearly struck a nerve. {npc_id} responded with irritation.\n"
                    
                elif not self.state.player.inventory.has_item(item):
                    output += f"You don't have the item: {item} in your inventory."
        print(output)
        return output

    ############################
    ### NPCS FUNCTIONS CALLS ###
    ############################

    def exit_dialogue(self):
        """
        Enter dialogue with a specific NPC.
        """
        print(f"DEBUG: exit_dialogue called with npc_id: {self.in_dialogue['npc_id']}")
        
        if not self.in_dialogue["npc_id"]:
            print(f"DEBUG: Not in dialogue, nothing to exit")
            return ""
        
        npc_id = self.in_dialogue["npc_id"]
        # chat_msg = self.dialogue.ask(npc_id, "Bye for now.")
        self.in_dialogue["npc_id"] = None
        print(f"DEBUG: Reset in_dialogue to: {self.in_dialogue}")

        return f"You step back and end the conversation with {npc_id}."

    def heal_player(self) -> str:
        """
        Heal the player via an NPC.
        """
        if not self.in_dialogue["npc_id"]:
            return ""

        npc_id = self.in_dialogue["npc_id"]
        npc = self.dialogue.find_agent(npc_id).persona.npc
        for ability in npc.abilities:
            if isinstance(ability, Healing) and npc.trust.current >= 60:
                # Heal the player
                heal = ability.logic
                healed_amnt = heal(self.state.player)
                return f"{ability.description}. The NPC gives you a weird potion that felt refreshing. {healed_amnt} HP."
            if isinstance(ability, Healing) and npc.trust.current < 60:
                return f"NPC doesn't consider you a friend yet."
        return f"This character has no healing talent."

    def poison_player(self) -> str:
        """
        poison the player via an NPC.
        """
        if not self.in_dialogue["npc_id"]:
            return ""

        npc_id = self.in_dialogue["npc_id"]
        npc = self.dialogue.find_agent(npc_id).persona.npc
        for ability in npc.abilities:
            if isinstance(ability, Poison) and npc.anger.current >= 60:
                # Heal the player
                poison = ability.logic
                poison(self.state.player)
                return f"{ability.description} .Player is now poisoned."
            if isinstance(ability, Poison) and npc.anger.current < 60:
                return f"NPC is losing patience and gives a threatening look."
        return f"The player provoked but the character is harmless."
    
    def attack_player(self) -> str:
        """
        attack the player via an NPC.
        """
        if not self.in_dialogue["npc_id"]:
            return ""

        npc_id = self.in_dialogue["npc_id"]
        npc = self.dialogue.find_agent(npc_id).persona.npc

        for ability in npc.abilities:
            if isinstance(ability, Attack) and npc.anger.current >= 60:
                # Heal the player
                attack = ability.logic
                damage = attack(self.state.player)
                return f"{ability.description}. Player is attacked.  {damage} HP."
            if isinstance(ability, Attack) and npc.anger.current < 60:
                return f"NPC is losing patience and gives a threatening look."
        return f"The player provoked but the character is harmless."
    


    def give_item_to_player(self, item_id: str) -> str:
        """
        Give an item to the player via an NPC.
        """
        if not self.in_dialogue["npc_id"]:
            raise ValueError("Not in dialogue with any NPC.")
        
        npc_id = self.in_dialogue["npc_id"]
        npc = self.dialogue.find_agent(npc_id).persona.npc

        if npc.trust.current > 90:
            item = npc.give_item(item_id, self.state.player.inventory)

            if item:
                return f"You received {item.name}."
            else:
                return f"This character doesn't have the item."
        else:
            return f"NPC doesn't trust you enough to give the item ."

    def increase_trust(self, amount: int) -> str:
        if not self.in_dialogue["npc_id"]:
            return ""
        
        npc_id = self.in_dialogue["npc_id"]
        # Ensure amount is between 0 and 100
        clipped_amount = max(10, min(amount, 60))
        print("Raising trust for NPC:", npc_id,
              f"by amount: {amount}->{clipped_amount} ")
        npc = self.dialogue.find_agent(npc_id).persona.npc
        if npc.trust.current + clipped_amount > npc.trust.max:
            return "NPC trusts you completely."
        npc.trust.increase(clipped_amount)
        return f"NPC trusts you more."

    def decrease_trust(self, amount: int) -> str:
        if not self.in_dialogue["npc_id"]:
            return ""
        
        npc_id = self.in_dialogue["npc_id"]
        # Ensure amount is between 0 and 100
        clipped_amount = max(10, min(amount, 60))
        print("Decreasing trust for NPC:", npc_id,
              f"by amount: {amount}->{clipped_amount} ")
        npc = self.dialogue.find_agent(npc_id).persona.npc
        if npc.trust.current - clipped_amount < 0:
            return "NPC doesn't trust you at all."
        npc.trust.decrease(clipped_amount)
        return f"NPC trusts you less."

    def update_sanity(self, sanity_change: int) -> None:
        if sanity_change != 0:
            if sanity_change < 0:
                return self.state.player.sanity_bar.decrease(abs(sanity_change))
            else:
                return self.state.player.sanity_bar.increase(sanity_change)

    def open_cell_door(self)-> str:
        """
        Open the initial cell door.
        """
        npc_id = self.in_dialogue["npc_id"]
        
        if not npc_id:
            raise ValueError("Not in dialogue with any NPC.")
        
        npc  = self.dialogue.find_agent(npc_id).persona.npc

        if not self.get_event("starting_cell_authorized").triggered and npc.id == "npc_echo":
            cell = self.state.map.get_cell_at_position(self.state.player.position)
            door = getattr(cell, "door", None)
            if door and door.locked and npc.trust.current >= 60:
                # Unlock the door
                door.unlock(self.state, external_condition = True)
                self.get_event("starting_cell_authorized").triggered = True
                self.in_dialogue["npc_id"] = None
                return "You have proven... alignment. Authorization transferred."
            elif door and door.locked and npc.trust.current < 60:
                return "You lack the profile required for command."
            elif door and not door.locked:
                return "Researcher Lee.. you already have the authorization."

        

    ########################
    ### TEST FUNCTIONS   ###
    ########################
    def place_player(self, position: Tuple[int, int]) -> str:
        """
        Place the player at a specific position on the map.
        """
        if not self.state.map.is_valid_position(position):
            print("Invalid position on the map.")
        else:
            self.state.player.position = position
            print(f"Player placed at {position}.")

    def update_chat_history_once(self):
        yield self.update_chat_history

    ########################
    ### INPUT PROCESSING ###
    ########################

    def get_npc_viz(self, n_id = None) -> str:
        if n_id:
            npc_id = n_id
        else:
            npc_id = self.in_dialogue["npc_id"]

        agent = self.dialogue.find_agent(npc_id)
        npc = agent.persona.npc
        return visualize_npc_bars(npc)

    def get_updated_player_viz(self) -> str:
        """
        Get the updated player visualization.
        """
        return visualize_player_bars(self.state.player)

    def get_event(self, event_name: str) -> Event:
        assert event_name in self.state.events, f"{event_name} event is not defined in the game state."
        event = self.state.events.get(event_name, None)
        return event
    
    def process_input(self, input_str: str):
        """
        Handle a raw player input:
        - Pass to DialogueManager if it is NPC dialogue
        - Or interpret as a game command (move, inspect, use item, etc.)
        - After LLM replies come back, route any function calls via fn_handler
        """

        profiles = {"Player": None, "NPC": None}
        try:
            ### ENV BLOCK ###
            if  not self.in_dialogue["npc_id"] and not self.get_event("descend_into_insanity").triggered:
                print("NOT IN DIALOGUE", self.in_dialogue["npc_id"])
                response = self.process_navigation_input(
                    input_str)
                self.state.current_map_render = visualize_map_blocks(
                    self.state.map, self.state.player.position, self.state.map.visited)
                self.collect_tags("ENVIRONMENT")
            
            ### LONG TERM ENDING ###
            elif self.state.player.is_dead():
                response = self.state.endings["health_zero"]["description"]
                profiles["Player"] = self.get_updated_player_viz()
                profiles["NPC"] = None
                self.last_response = response, "Narrator", profiles, self.state.current_map_render, True
                return response, "Narrator", profiles, self.state.current_map_render, True
            
            elif self.state.player.is_imprisoned():
                response = self.state.endings["doctor_anger_100"]["description"]
                profiles["Player"] = self.get_updated_player_viz()
                profiles["NPC"] = None
                self.last_response = response, "Narrator", profiles, self.state.current_map_render, True
                return response, "Narrator", profiles, self.state.current_map_render, True
            
            elif self.state.player.sanity_bar.current <= 0:
                response = self.state.endings["sanity_zero"]["description"]
                profiles["Player"] = self.get_updated_player_viz()
                profiles["NPC"] = None
                self.last_response = response, "Narrator", profiles, self.state.current_map_render, True
                return response, "Narrator", profiles, self.state.current_map_render, True
            
            elif self.get_event("descend_into_insanity").triggered:
                response = self.get_event("descend_into_insanity").description
            ### LONG TERM ENDING ###

            ### GAME END THROUGH ELEVATOR ###
            if self.get_event("last_elevator_entered").triggered:
                ending = self.state.endings.get("last_elevator_entered", None)
                if ending:
                    response = ending["description"]
                else:
                    raise ValueError("Custom ending not found in game state.")
                
                profiles["Player"] = self.get_updated_player_viz()
                profiles["NPC"] = None

                update_chat_history = next(self.update_chat_history_once(), None)

                if update_chat_history:
                    update_chat_history(response, "Narrator", profiles, None)

                self.last_response = response, "Narrator", profiles, None, True
                return response, "Narrator", profiles, None, True
            ### GAME END THROUGH ELEVATOR ###


            ### DIALOGUE BLOCK ###
            if self.in_dialogue["npc_id"] and not self.get_event("descend_into_insanity").triggered:
                
                temp_in_dialogue = self.in_dialogue["npc_id"] ## secure the state in case of exit dialogue

                print("IN DIALOGUE", self.in_dialogue["npc_id"])
                response, meter_changes = self.dialogue.ask(
                    self.in_dialogue["npc_id"], input_str)
                
                trust_change, anger_change, sanity_change = meter_changes.get(
                    "trust_change", 0), meter_changes.get("anger_change", 0), meter_changes.get("sanity_change", 0)
                print(
                    f"Trust change: {trust_change}, Anger change: {anger_change}, Sanity change: {sanity_change}")



                if not self.in_dialogue["npc_id"]:
                    new_response = self.env_agent.describe("you step back", f"{temp_in_dialogue} says ''{response}''.")
                    response = new_response

                if anger_change != 0 or trust_change != 0 or sanity_change != 0:
                    npc = self.dialogue.find_agent(
                        temp_in_dialogue).persona.npc
                    changes = []
                    if anger_change != 0:
                        change_amount = npc.update_anger(anger_change)
                        if change_amount != 0:
                            changes.append("Anger {pre} by {anger_change}".format(pre = "increased" if anger_change > 0 else "decreased", anger_change=change_amount))

                    if trust_change != 0:
                        change_amount = npc.update_trust(trust_change)
                        if change_amount != 0:
                            changes.append("Trust {pre} by {trust_change}".format(pre = "increased" if trust_change > 0 else "decreased", trust_change=change_amount))
                        
                    if sanity_change != 0:
                        change_amount = self.update_sanity(sanity_change)
                        if change_amount != 0:
                            changes.append("Sanity {pre} by {sanity_change}".format(pre = "increased" if sanity_change > 0 else "decreased", sanity_change=change_amount))

                    if changes:
                        changes_str = "\n [" + ";".join(changes)+"]"
                        response += changes_str
                        print(response)
                        print("Updated NPC anger and trust:", npc.anger.current, npc.trust.current)

                profiles["NPC"] = self.get_npc_viz(temp_in_dialogue)
                    

                self.collect_tags("NPC", temp_in_dialogue)



            ### IN TURN CHECK FOR ENDINGS ###
            
            step_result = self.game_step(input_str)

            print("STEP RESULT", step_result)

            if self.state.player.is_dead():
                self.game_finished = True
                ending = self.state.endings.get("health_zero")
                if ending:
                    response = self.state.endings["health_zero"]["description"]

            elif self.state.player.is_imprisoned():
                self.game_finished = True
                ending = self.state.endings.get("doctor_anger_100")
                print(1, True)
                if ending:
                    print(2, True)
                    response = self.state.endings["doctor_anger_100"]["description"]

            elif self.state.player.sanity_bar.current <= 0:
                self.game_finished = True
                ending = self.state.endings.get("sanity_zero")
                if ending:
                    response = self.state.endings["sanity_zero"]["description"]

            ### IN TURN CHECK FOR ENDINGS ###
            elif step_result != "":
                response = self.env_agent.describe( response, step_result) if not self.get_event("descend_into_insanity").triggered else self.env_agent.describe(response, step_result, False)
           

           ### OUTPUT PARAMETERS ENDINGS ###
            profiles["Player"] = self.get_updated_player_viz()
            role = "Narrator" if not self.in_dialogue["npc_id"] else self.in_dialogue["npc_id"]
            
            ### STATE MANAGEMENT ###
            self.update_chat_history(response, role, profiles, self.state.current_map_render)
            self.last_response = response, role, profiles, self.state.current_map_render, self.game_finished 
            return response, role, profiles, self.state.current_map_render, self.game_finished 

        except Exception as e:
            error_message = f"CRITICAL. Exception in backend detected: {e}"
            print(error_message)
            traceback.print_exc()
            curr_agent = self.in_dialogue["npc_id"] if self.in_dialogue["npc_id"] else "Narrator"
            profiles["Player"] = self.get_updated_player_viz()
            if curr_agent != "Narrator":
                profiles["NPC"] = self.get_npc_viz()
            return error_message, curr_agent, profiles, self.state.current_map_render, False


    def process_navigation_input(self, text):
        # free form exploration
        env_resp = self.env_agent.reply(text)
        self.state.map.update_visited(self.state.player.position)
        return env_resp.content

    def lever_logic(self, user_input, cell_items):
        solve_patterns = [
            "flip lever",
            "pull lever",
            "use lever",
            "flick lever",
            "activate lever",
            ".*lever.*"]
        for item in cell_items:
            if item["id"] == "lever":
                # if flick command
                if matches_solve_pattern(user_input, solve_patterns):
                    item_obj = get_item(item["id"])
                    target_power_box_id = item_obj.args["target_item_id"]
                    power_box = get_item(target_power_box_id)
                    power_box.args["activated"] = True
                    return_msg = "You pull the lever. You hear a distant click as the power box hums to life."
                    # Directly activate elevator because we make it as simple as possible :')

                    for elevator in self.state.map.elevators:
                        if str(elevator.from_pos[1]) == "1":
                            # If floor 1
                            elevator.unlock(self.state, external_condition=True)
                            self.get_event("lever_activated").triggered = True
                            return_msg += self.get_event("lever_activated").description
                            return return_msg
        return ""


    ## F3 ##
    def check_doctor_vaccine(self) -> str:
        """
        If trust ≥80 and vaccine still in his inventory → transfer to player.
        """
        current_dialogue = self.in_dialogue["npc_id"]
        if current_dialogue != "npc_drEliasVire":
            return ""

        npc = self.dialogue.find_agent(current_dialogue).persona.npc
        if npc.trust.current >= 2 and npc.inventory.has_item("vaccine_floor3"):
            npc.give_item("vaccine_floor3", self.state.player.inventory)
            print("(VACCINE GAINED)")

            # --- UNBLOCK ALL PATIENTS ON FLOOR-3 ---
            for p in self.state.map.npcs:
                print(p)
                if p.position[1] == 3 and p.trust_block is False:
                    p.unblock_trust()

            self.in_dialogue["npc_id"] = None

            return (
                "Dr Vire smiles grimly as he turns away from you:\n"
                "\"There are many lost souls on this floor; finish the objective.\"\n"
                "**You received the Experimental Vaccine.**"
            )

        return ""

    def use_vaccine_on_patient(self, npc_id: str) -> str:
        """
        Give vaccine to a patient NPC; increases trust and consumes the item.
        ### YOU ONLY NEED TO HEAL 1 PATIENT TO GET THE PASSWORD. ###
        """
        patient_agent = self.dialogue.find_agent(npc_id)

        cell = self.state.map.get_cell_at_position(self.state.player.position)
        npcs = [{"id": npc.id, "name": npc.description} for npc in getattr(cell, "_npcs", [])]
        found_npc = False

        for _npc in npcs:
            if _npc["id"] == npc_id:
                found_npc = True

        if not patient_agent or not found_npc:
            return "No such patient here."

        patient = patient_agent.persona.npc
        inv = self.state.player.inventory
        if not inv.has_item("vaccine_floor3"):
            return "You don't have the vaccine."
        # consume item
        for itm in inv.items:
            if itm.id == "vaccine_floor3":
                inv.remove_item(itm)
                break

        patient.trust.increase(60)

        # REWARD once per run
        if not self.f3_password_given and patient.trust.current >= 60:
            self.f3_password_given = True

            # unlock the elevator now:
            elev = self.state.map.get_by_id("e_11_3")
            if elev:
                elev.unlock(self.state, external_condition = True)

            return (
                f"You administer the vaccine to {patient.id}. "
                "Their eyes clear and they whisper a code:\n"
                f"\"{self.f3_password}\"  \n"
                "You know know the password and can you use the elevator."
            )

        return f"You administer the vaccine to {patient.id}. They calm down."

    def register_f3_functions(self):
        self.fn_handler.register("use_vaccine_on_patient", self.use_vaccine_on_patient)
        vaccine_def = {
            "name": "use_vaccine_on_patient",
            "description": "Inject the vaccine into a patient.",
            "parameters": {
                "type": "object",
                "properties": {
                    "npc_id": {
                        "type": "string",
                        "description": "The ID of the NPC to use the vaccine on"
                    }
                },
                "required": ["npc_id"]
            }
        }
        self.env_agent.function_defs.append(vaccine_def)



    ################################



    def game_step(self, user_input):
        step_result = ""

        level_output = self.level_step(user_input)
        if level_output:
            step_result += f"\n{level_output}"

        post_turn_output = self.post_turn_status_step(user_input)

        if post_turn_output:
            step_result += f"\n{post_turn_output}"


        return step_result

    def level_step(self, user_input):
        # Runs before every game step
        # Find the cell object where the player is
        player_pos = self.state.player.position
        cell = self.state.map.get_cell_at_position(player_pos)

        # Core info
        cell_id = cell.id
        description = cell.description or self.state.map.map_dict[
            "floors"][player_pos[1] - 1]["description"]
        cell_items = list([{"id": item.id, "name": item.name}
                           for item in getattr(cell, "_items", [])])

        # F1 Floor Logic
        if self.state.player.position[1] == 1:
            
            if self.get_event("starting_cell_authorized").triggered and not self.get_event("escaped_starting_cell").triggered:
                self.get_event("escaped_starting_cell").triggered = True

                return self.get_event("starting_cell_authorized").description
            
            # Check for lever (Power Puzzle F1)
            if not self.get_event("lever_activated").triggered:
                return self.lever_logic(user_input, cell_items)

        # F2 Floor Logic
        if self.state.player.position[1] == 2:
            ann_puzzle = self.state.puzzles.get("girl_puzzle", None)
            assert ann_puzzle is not None, "Ann's puzzle is not defined in the game state."
            mimi_door = self.state.map.get_door("d_23_2")
            mimi_room = self.state.map.get_by_id(mimi_door.room_id)

            # check if puzzle is solved, unlock mimi's door
            ann_puzzle.validate()
            print("ANN PUZZLE", ann_puzzle.is_solved)

            if ann_puzzle.is_solved:
                event = self.get_event("mimi_revived")
                if not event.triggered:
                    # Event of mimi coming to life
                    EVENT_STRING = event.description
                    event.triggered = True

                    # unlock the door to mimi's room
                    mimi_door.unlock(self.state, external_condition=True)

                    # return event string
                    return EVENT_STRING
                
            # trigger key event if player accessed mimi's room
            event = self.get_event("mimi_found")
            if self.state.player.position == mimi_room.position and not event.triggered:
                
                EVENT_STRING = event.description
                event.triggered = True
                # return event string
                return EVENT_STRING
            

            # Manage Mimic NPC if player triggereed insanity puzzle
            if self.state.player.is_insane() and not self.in_dialogue["npc_id"]:
                mimic = MimicNPC(
                        context=Context(),
                        id="mimic_npc",
                        description="A strange, unsettling presence that seems to mimic your every move and word.",
                        background = "Subconscious manifestation of your own twisted psyche, reflecting your fears and doubts.",
                        knowledge="Everything you know, but twisted and distorted.",
                        character_traits=[],
                        abilities=[],
                        is_key_npc=True
                    )
                # call generate_response with user_input as argument; the method uses the context from the chat history for the LLM to generate text
                return f"You see an entity that looks like but not quite, an image ? an illusion, it echoes: '{mimic.generate_response(user_input)}'" 


        # F3 Floor Logic
        if self.state.player.position[1] == 3:
            pass

        return None

    def post_turn_status_step(self, user_input) -> str:
        # TODO: Implement a check for the Sanity Puzzle (player.sanity < 30...) and also implement the Sanity Puzzle Mimic NPC (that acts like the player himself)
        # Also here we can implement poison effect (if player.poisoned: health -= 5...)
        # This method is called after each interaction (i.e. prompt) of the player (at the end), the output is appended to the llm response. So make the return value game output worthy.

        res = ""

        player = self.state.player

        # process status effects and update player health/sanity
        player.update_bars()

        # check death/ insanity states
        if player.is_dead():
            ending = self.state.endings.get("health_zero")
            if ending:
                generated_epilogue = self.ending_agent.generate_epilogue(ending, self.tag_agent.current_tags, self.state.player)
                self.state.endings["health_zero"]["description"] = generated_epilogue
                return generated_epilogue
            return ("Your health has dropped to 0. You have died.\n")
        
        if player.sanity_bar.current <= 0:
            ending = self.state.endings.get("sanity_zero")
            if ending:
                generated_epilogue = self.ending_agent.generate_epilogue(ending, self.tag_agent.current_tags, self.state.player)
                self.state.endings["sanity_zero"]["description"] = generated_epilogue
                return generated_epilogue
            return ("Your sanity has dropped to 0.\n")

        # Doctor anger ending (only on floor 3)
        if self.state.player.position[1] == 3:
            doctor = next((npc for npc in self.state.map.npcs if npc.id == "npc_drEliasVire"), None)
            if doctor and getattr(doctor, 'anger', None) and doctor.anger.current == 100:
                self.state.player.apply_imprisoned_status()
                ending = self.state.endings.get("doctor_anger_100")
                if ending:
                    generated_epilogue = self.ending_agent.generate_epilogue(ending, self.tag_agent.current_tags, self.state.player)
                    self.state.endings["doctor_anger_100"]["description"] = generated_epilogue
                return generated_epilogue

        # --- Sanity Puzzle ---
        sanity_puzzle = self.state.puzzles.get("sanity_limit")
        if isinstance(sanity_puzzle, SanityPuzzle) and sanity_puzzle.validate({}) and not player.is_insane():
            player.apply_insane_status()
            player.apply_losing_sanity_status(5)
            event = self.get_event("descend_into_insanity")
            event.triggered = True

            # If player is insane, we leave conversation with NPCs
            if self.in_dialogue["npc_id"]:
                self.in_dialogue["npc_id"] = None
                return "You try to focus on their face. The mouth moves, but you can't tell what's being said. Their features swirl—eyes where they shouldn't be, skin pulsing like wax near flame. For a moment, they look like someone else. Then like you. You started to lose your grip on reality. You take a step back and stop talking."

            elif not self.in_dialogue["npc_id"]:
                return "Everything starts to warp, you heard a whisper in your ear calling your name. You begin to lose your connection to reality. You need to get out of here."

        # F3 Floor Logic
        if self.state.player.position[1] == 3:
            return self.check_doctor_vaccine()

if __name__ == "__main__":
    engine = GameEngine.initialize()
    #test death
    # engine.state.player.health_bar.current = 0
    # response = engine.process_input("test")
    # print(response)

    #test escape
    # engine = GameEngine.initialize()
    # engine.state.player.position = ([1, 1], 3) 
    # response = engine.move_to("e_11_3")
    # print(response)
    
    #test doctor anger
    # engine = GameEngine.initialize()
    # doctor = next(npc for npc in engine.state.map.npcs if npc.id == "npc_drEliasVire")
    # doctor.anger.current = 100
    # engine.state.player.position = ([1, 1], 3)  # Any valid position on floor 3
    # response = engine.process_input("test")
    # print(response)
    
    #test sanity ending
    # engine = GameEngine.initialize()
    # engine.state.player.sanity_bar.current = 0
    # response = engine.process_input("test")
    # print(response)
