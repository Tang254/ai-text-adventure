from backend.model.player import Player
from backend.ai.persona import Narrator
from backend.ai.function_handler import FunctionCallHandler
from backend.ai.chat_client import ChatClient, ChatMessage
from backend.ai.context import Context
from backend.ai.persona import Persona
from typing import List, Dict, Optional, TYPE_CHECKING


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
                            "description": "The ID of the item to give to the player"
                        }
                    },
                    "required": ["npc_id", "item_id"]
                }
            },
            {
                "name": "increase_trust",
                "description": "Increase the level of trust of the NPC, call this whenever the Player aligns with the NPC or does something good for them",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC that the player is talking to"
                        },
                        "amount": {
                            "type": "integer",
                            "description": "The amount of trust to increase between 10 and 15"
                        }
                    },
                    "required": ["npc_id", "amount"]
                }
            },
            {
                "name": "decrease_trust",
                "description": "Decrease the level of trust of the NPC, call this whenever the Player does something bad for the NPC or the NPC is hostile or the player disaligns with them",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC that the player is talking to"
                        },
                        "amount": {
                            "type": "integer",
                            "description": "The amount of trust to increase between 10 and 15"
                        }
                    },
                    "required": ["npc_id", "amount"]
                }
            }
        ]


class EnvironmentAgent(Agent):
    """
    An NPCAgent‐style interface, but for world/exploration.
    """

    def __init__(
        self,
        fn_handler: FunctionCallHandler,
        player: Player
    ):
        client = ChatClient()
        ctx = Context(long_term_summary="")
        super().__init__(Narrator(player), client, ctx, fn_handler, self.define_functions())

    def define_functions(self):
        return [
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
                "description": "Describe the player's inventory, including items and their descriptions.",
                "parameters": {
                }
            }
        ]

    def reply(self, player_input: str):
        return super().reply(player_input, is_narrator=True)
