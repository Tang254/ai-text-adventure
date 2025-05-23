from ai_text_adventure.backend.ai.npc_agent import NPCAgent
from ai_text_adventure.backend.ai.persona import Persona
from ai_text_adventure.backend.ai.context import Context
from ai_text_adventure.backend.ai.chat_client import ChatClient, ChatMessage
from ai_text_adventure.backend.ai.function_handler import FunctionCallHandler
from ai_text_adventure.backend.model.npc import NPC

class EnvironmentAgent(NPCAgent):
    """
    An NPCAgent‐style interface, but for world/exploration.
    """

    @classmethod
    def from_state(cls, state, fn_handler):
        # build a “system” prompt describing your rules and how to call functions
        env_prompt = (
            "You are the game environment. "
            "You know the player's field of view and valid actions. "
            "When the user says something, return a descriptive response, "
            "and if they intend to move or inspect, call the corresponding function."
            "When you describe any NPCs, Corridors, Rooms, Elevators use their description and name them"
        )
        client = ChatClient()
        ctx = Context(long_term_summary="")
        # define the function schemas your env_agent can call
        # full list of functions the LLM may call
        function_defs = [
            {
                "name": "move_to",
                "description": "Move the player through a door or elevator",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "unlockable_id": {
                            "type": "string",
                            "description": "The ID of the door or elevator to use"
                        }
                    },
                    "required": ["unlockable_id"]
                }
            },
            {
                "name": "describe_fov",
                "description": "Describe what the player currently sees",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "enter_dialogue",
                "description": "Begin a conversation with the given NPC",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC to talk to"
                        }
                    },
                    "required": ["npc_id"]
                }
            },
            {
                "name": "exit_dialogue",
                "description": "End the conversation with the current NPC",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC to stop talking to"
                        }
                    },
                    "required": ["npc_id"]
                }
            },
            {
                "name": "inspect_item",
                "description": "Get details about an item in the room or inventory",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "item_id": {
                            "type": "string",
                            "description": "The ID of the item to inspect"
                        }
                    },
                    "required": ["item_id"]
                }
            },
            {
                "name": "pick_up_item",
                "description": "Pick up an item from the room into the player's inventory",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "item_id": {
                            "type": "string",
                            "description": "The ID of the item to pick up"
                        }
                    },
                    "required": ["item_id"]
                }
            }
        ]

        env_npc = NPC.only_sys_prompt("environment", env_prompt, is_narrator=True)
        return cls(
            Persona(env_npc),
            client,
            ctx,
            fn_handler,
            function_defs
        )



    def reply(self, player_input: str):
        # inject the latest FOV as system context
        fov = self.fn_handler.registry["describe_fov"]()
        sys_msg = ChatMessage("system", f"FOV: {fov}")
        self.context.add_message(sys_msg)
        return super().reply(player_input, is_narrator=True)
