from backend.model.player import Player
from backend.ai.persona import Narrator
from backend.ai.function_handler import FunctionCallHandler
from backend.ai.chat_client import ChatClient, ChatMessage
from backend.ai.context import Context
from backend.ai.persona import Persona
from typing import List, Dict, Optional, TYPE_CHECKING, Tuple


class Agent:
    def __init__(
        self,
        persona: Persona,
        client: ChatClient,
        context: Context,
        fn_handler: FunctionCallHandler,
        function_defs: Optional[List[Dict]] = None,
    ):
        self.persona = persona
        self.client = client
        self.context = context
        self.fn_handler = fn_handler
        self.function_defs = function_defs or []

    def get_npc_alignment(self) -> str:
        npc_alignment = "\n".join([f"{label}: {value.current}/{value.max}" for label, value in zip(
            ["Trust", "Anger"], [self.persona.npc.trust, self.persona.npc.anger])])
        return npc_alignment

    def get_player_status(self) -> str:
        player_status = str(self.persona.player)
        return player_status

    def get_fov(self) -> str:
        return self.fn_handler.registry["describe_fov"]()

    def reply(self, player_input: str, is_narrator=False) -> ChatMessage:
        """
        - Add the player's message to history.
        - Build the chat payload: systemPrompt + recent context + this user input.
        - Call the LLM via ChatClient.send(...)
        - Append the assistant response to history.
        - Return the assistant ChatMessage.
        """
        # 1) Build the message list
        messages: List[ChatMessage] = []

        # a) system prompt
        messages.append(ChatMessage(
            role="system", content=self.persona.system_prompt))

        # 2) Record player message
        if is_narrator:
            user_msg = ChatMessage(
                role="user", content=self.persona.query_prompt.format(player_command=player_input, player_status=self.get_player_status(), environment_information=self.get_fov()))
        else:
            user_msg = ChatMessage(
                role="user", content=self.persona.query_prompt.format(input=player_input, npc_alignment=self.get_npc_alignment()))

        # b) long-term summary
        if self.context.long_term_summary:
            messages.append(ChatMessage(
                role="system", content=f"SUMMARY: {self.context.long_term_summary}"))
        # c) short-term history
        messages.extend(self.context.get_recent())
        # d) the new user message again for clarity
        messages.append(user_msg)

        # 3) Call AzureOpenAI
        reply_msg = self.client.send(messages, functions=self.function_defs)

        # 4) If model requested a function call, dispatch it
        if reply_msg.function_call:
            print("Function call detected:", reply_msg.function_call.name)
            function_response = self.fn_handler.handle(reply_msg)
            # (re-query the model for a follow-up admission ? )
            # yes
            function_response_msg = ChatMessage(
                role=f"function",  # call: {reply_msg.function_call.name}",
                content=function_response,
                name=reply_msg.function_call.name
            )

            # Add user msg + function call + function result to context
            messages.append(reply_msg)  # Function call message
            messages.append(function_response_msg)  # Function result message

            if is_narrator:
                fov = self.fn_handler.registry["describe_fov"]()
                sys_msg = ChatMessage("system", f"FOV: {fov}")
                messages.append(sys_msg)

            # Ask model again with function result
            follow_up_msg = self.client.send(messages)

            # Save context
            self.context.add_message(user_msg)
            self.context.add_message(reply_msg)  # Function call
            self.context.add_message(function_response_msg)  # Function output
            self.context.add_message(follow_up_msg)  # Final response

            return follow_up_msg

        elif is_narrator:
            fov = self.fn_handler.registry["describe_fov"]()
            sys_msg = ChatMessage(
                "system", "You tried something, but nothing happened. \n FOV: {fov}".format(fov=fov))

            messages.append(sys_msg)

            follow_up_msg = self.client.send(messages)
            self.context.add_message(user_msg)
            self.context.add_message(reply_msg)  # Function call
            self.context.add_message(follow_up_msg)  # Final response

            return follow_up_msg

        # extend short-term history with the user question (without query prompt formatting)
        self.context.add_message(ChatMessage(
            role="user", content=player_input))

        # 5) Record the assistant response
        self.context.add_message(reply_msg)

        return reply_msg


class TrustEvaluator:
    """
    Evaluates conversations to determine trust/anger adjustments for NPCs.
    Third LLM agent focused on relationship dynamics.
    """
    
    def __init__(self, client: ChatClient = None):
        self.client = client or ChatClient(model="gpt-4o-mini", temperature=0.3, max_tokens=256)
        self.system_prompt = """You are a relationship evaluator for a horror game. Your job is to assess how conversations affect NPC trust and anger levels.

Evaluate the conversation and return trust/anger adjustments. Consider:
- The NPC's personality traits and background
- The player's respectfulness and approach
- The NPC's current trust and anger levels
- The context and tone of the conversation

Return a JSON response with trust_change and anger_change values between -20 and +20:
- trust_change: How much the NPC's trust in the player changes
- anger_change: How much the NPC's anger toward the player changes

Guidelines for change values:
- 0-5: Minor changes (polite conversation, small gestures)
- 6-12: Moderate changes (meaningful interactions, clear respect/disrespect)
- 13-20: Major changes (significant actions, strong emotional responses, betrayal)

Example responses:
- Minor interaction: {"trust_change": 3, "anger_change": -2}
- Moderate interaction: {"trust_change": 10, "anger_change": 8}
- Major interaction: {"trust_change": 18, "anger_change": -15}"""

    def evaluate_conversation(
        self,
        npc_info: Dict,
        player_input: str,
        npc_response: str
    ) -> Tuple[int, int]:
        """
        Evaluate a conversation exchange and return trust/anger adjustments.
        
        Args:
            npc_info: Dictionary containing NPC's traits, background, and current trust/anger
            player_input: The player's message
            npc_response: The NPC's response
            
        Returns:
            Tuple of (trust_change, anger_change) integers
        """

        evaluation_prompt = f"""NPC Information:
ID: {npc_info['id']}
Description: {npc_info['description']}
Background: {npc_info['background']}
Traits: {', '.join(npc_info['traits'])}
Current Trust: {npc_info['trust_level']}/100
Current Anger: {npc_info['anger_level']}/100

Conversation:
Player: {player_input}
NPC: {npc_response}

Evaluate the conversation and return trust/anger changes. Consider the intensity of the interaction and provide appropriate change values."""

        messages = [
            ChatMessage(role="system", content=self.system_prompt),
            ChatMessage(role="user", content=evaluation_prompt)
        ]
        
        response = self.client.send(messages)
        
        try:
            import json
            changes = json.loads(response.content)
            
            # Ensure values are within bounds (now ±20)
            trust_change = max(min(changes.get('trust_change', 0), 20), -20)
            anger_change = max(min(changes.get('anger_change', 0), 20), -20)
            
            return trust_change, anger_change
            
        except (json.JSONDecodeError, KeyError):
            return 0, 0


class SanityEvaluator:
    """
    Evaluates conversations and item interactions to determine sanity changes for the player.
    Third LLM agent focused on psychological impact.
    """
    
    def __init__(self, client: ChatClient = None):
        self.client = client or ChatClient(model="gpt-4o-mini", temperature=0.3, max_tokens=256)
        self.system_prompt = """You are a psychological evaluator for a horror game. Your job is to assess how conversations and interactions affect a player's mental state (sanity).

Evaluate the psychological impact of conversations and item interactions on the player's sanity. Consider:
- The disturbing nature of the conversation content
- Psychological manipulation or gaslighting
- Exposure to traumatic or unsettling information
- The player's current mental state
- The horror/thriller context of the game

Return a JSON response with a single integer value for sanity_change between -15 and +10:
- Negative values: Decrease sanity (disturbing content)
- Positive values: Increase sanity (reassuring content)
- 0: No change

Example response: {"sanity_change": -5}"""

    def evaluate_conversation(
        self,
        npc_info: Dict,
        player_input: str,
        npc_response: str,
        current_sanity: int
    ) -> int:
        """
        Evaluate a conversation exchange and return sanity adjustment.
        
        Args:
            npc_info: Dictionary containing NPC's traits, background, and behavior
            player_input: The player's message
            npc_response: The NPC's response
            current_sanity: Player's current sanity level (0-100)
            
        Returns:
            Integer representing sanity change (-15 to +10)
        """

        evaluation_prompt = f"""NPC Information:
ID: {npc_info['id']}
Description: {npc_info['description']}
Background: {npc_info['background']}
Traits: {', '.join(npc_info['traits'])}

Player's Current Sanity: {current_sanity}/100

Conversation:
Player: {player_input}
NPC: {npc_response}

Evaluate the psychological impact of this conversation on the player's sanity."""

        messages = [
            ChatMessage(role="system", content=self.system_prompt),
            ChatMessage(role="user", content=evaluation_prompt)
        ]
        
        response = self.client.send(messages)
        
        try:
            import json
            changes = json.loads(response.content)
            sanity_change = max(min(changes.get('sanity_change', 0), 10), -15)
            return sanity_change
            
        except (json.JSONDecodeError, KeyError):
            return 0

    def evaluate_item_interaction(
        self,
        item_info: Dict,
        current_sanity: int
    ) -> int:
        """
        Evaluate the psychological impact of picking up or interacting with an item.
        
        Args:
            item_info: Dictionary containing item details
            current_sanity: Player's current sanity level (0-100)
            
        Returns:
            Integer representing sanity change (-15 to +10)
        """

        evaluation_prompt = f"""Item Information:
ID: {item_info['id']}
Name: {item_info['name']}
Description: {item_info['description']}

Player's Current Sanity: {current_sanity}/100

Evaluate the psychological impact of this item on the player's sanity."""

        messages = [
            ChatMessage(role="system", content=self.system_prompt),
            ChatMessage(role="user", content=evaluation_prompt)
        ]
        
        response = self.client.send(messages)
        
        try:
            import json
            changes = json.loads(response.content)
            sanity_change = max(min(changes.get('sanity_change', 0), 10), -15)
            return sanity_change
            
        except (json.JSONDecodeError, KeyError):
            return 0


class NPCAgent(Agent):
    """
    A self‐contained chat agent for one NPC.
    """

    def __init__(
        self,
        persona: Persona,
        client: ChatClient,
        context: Context,
        fn_handler: FunctionCallHandler,
        function_defs: Optional[List[Dict]] = None,
    ):
        super().__init__(persona, client, context, fn_handler, self.define_functions())

    def reply(self, player_input: str):
        return super().reply(player_input, is_narrator=False)

    def define_functions(self):
        return [
            {
                "name": "describe_fov",
                "description": "Describe what the player currently sees",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "end_conversation",
                "description": "End the conversation with the current NPC, call this whenever the Player wants to move away, do something else or not talk to you anymore",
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
                "name": "heal_player",
                "description": "Heal the player using the current NPC, call this whenever the Player asks for healing or the NPC offers healing",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC that the player is talking to"
                        }
                    },
                    "required": ["npc_id"]
                }
            },
            {
                "name": "poison_player",
                "description": "Poison the player using the current NPC, call this if the NPC is hostile or the player asks for it",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC that the player is talking to"
                        }
                    },
                    "required": ["npc_id"]
                }
            },
            {
                "name": "give_item",
                "description": "Give an item to the player from the NPC, call this whenever the Player asks for the item or the NPC offers it",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC that the player is talking to"
                        },
                        "item_id": {
                            "type": "string",
                            "description": "The ID of the item to give"
                        }
                    },
                    "required": ["npc_id", "item_id"]
                }
            },
            {
                "name": "increase_trust",
                "description": "Increase the NPC's trust in the player",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC that the player is talking to"
                        },
                        "amount": {
                            "type": "integer",
                            "description": "Amount to increase trust by (10-20)"
                        }
                    },
                    "required": ["npc_id", "amount"]
                }
            },
            {
                "name": "decrease_trust",
                "description": "Decrease the NPC's trust in the player",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC that the player is talking to"
                        },
                        "amount": {
                            "type": "integer",
                            "description": "Amount to decrease trust by (10-20)"
                        }
                    },
                    "required": ["npc_id", "amount"]
                }
            }
        ]


class EnvironmentAgent(Agent):
    """
    The narrator agent that describes the environment and handles player actions.
    """

    def __init__(
        self,
        fn_handler: FunctionCallHandler,
        player: Player
    ):
        persona = Narrator(player)
        client = ChatClient()
        context = Context()
        super().__init__(persona, client, context, fn_handler, self.define_functions())

    def define_functions(self):
        return [
            {
                "name": "move_to",
                "description": "Move the player to a specific location",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "direction": {
                            "type": "string",
                            "description": "Direction to move (north, south, east, west, forward, backward, left, right)",
                            "enum": ["north", "south", "east", "west", "forward", "backward", "left", "right"]
                        }
                    },
                    "required": ["direction"]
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
                "description": "Start a conversation with an NPC",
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
                "description": "Get details about an item in the room/corridor.",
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
                "description": "Pick up an item from the room/corridor into the player's inventory",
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
            },
            {
                "name": "describe_inventory",
                "description": "Returns a string describing the player's current inventory.",
                "parameters": {
                }
            }
        ]

    def reply(self, player_input: str):
        return super().reply(player_input, is_narrator=True)
