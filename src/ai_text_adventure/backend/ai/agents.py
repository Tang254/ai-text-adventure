from backend.model.player import Player
from backend.ai.persona import Narrator
from backend.ai.function_handler import FunctionCallHandler
from backend.ai.chat_client import ChatClient, ChatMessage
from backend.ai.context import Context
from backend.ai.persona import Persona, Operator
from typing import List, Dict, Optional, TYPE_CHECKING, Tuple
from pydantic import BaseModel

class Agent:
    def __init__(
        self,
        persona: Persona,
        client: ChatClient,
        context: Context,
        fn_handler: FunctionCallHandler,
        operator: Operator = None,
        function_defs: Optional[List[Dict]] = None,
    ):
        self.persona = persona
        self.operator = operator
        self.client = client
        self.context = context
        self.operator_context = Context() if operator else None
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
    
    def describe(self, player_input: str, outcome: Optional[str], player_sane = True) -> str:
        if player_sane:
            narrator_msg = ChatMessage(
                role="user", content=self.persona.query_prompt.format(player_command=player_input, command_outcome=outcome, player_status=self.get_player_status(), environment_information=self.get_fov(), player_inventory=str(self.persona.player.inventory)))
        else:
            narrator_msg = ChatMessage(
                role="user", content=self.persona.query_prompt.format(player_command="You can't focus on anything.", command_outcome=outcome, player_status=self.get_player_status(), environment_information="You are surrounded by your thoughts and you see absolutely nothing else.", player_inventory=""))
            print("T", player_input)
            print("D", outcome)
        return self.client.send(
                [narrator_msg]).content

    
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
        operator_messages: List[ChatMessage] = []
        # 2) Record player message
        if is_narrator:
            # OPERATOR SECTION
            # a) system prompt for operator

            operator_messages.append(ChatMessage(
                role="system", content=self.operator.system_prompt))

            # b) context for operator
            if self.operator_context.long_term_summary:
                operator_messages.append(ChatMessage(
                    role="system", content=f"SUMMARY: {self.operator_context.long_term_summary}"))
            operator_messages.extend(self.operator_context.get_recent())

            # c) query for operator
            operator_msg = ChatMessage(
                role="user", content=self.operator.query_prompt.format(player_command=player_input, player_status=self.get_player_status(), environment_information=self.get_fov(), player_inventory=str(self.persona.player.inventory)))
            operator_messages.append(operator_msg)

            # d) extend context of operator
            self.operator_context.add_message(ChatMessage(
                role="user", content="player_input:\n" + player_input))

            # e) send operator query
            operator_reply = self.client.send(
                operator_messages, functions=self.function_defs)

            function_response = ""
            # f) handle operator function calls
            if operator_reply.function_call:
                print("Function call detected:",
                      operator_reply.function_call.name)
                function_response = self.fn_handler.handle(operator_reply)

                function_response_msg = ChatMessage(
                    role=f"function",  # call: {reply_msg.function_call.name}",
                    content=function_response,
                    name=operator_reply.function_call.name
                )
                self.operator_context.add_message(
                    function_response_msg)

            # NARRATOR SECTION
             # a) system prompt for narrator
            messages.append(ChatMessage(
                role="system", content=self.persona.system_prompt))

            # b) context for narrator
            # if self.context.long_term_summary:
            #     messages.append(ChatMessage(
            #         role="system", content=f"SUMMARY: {self.context.long_term_summary}"))
            # messages.extend(self.context.get_recent())

            # c) query for narrator
            narrator_msg = ChatMessage(
                role="user", content=self.persona.query_prompt.format(player_command=player_input, command_outcome=function_response, player_status=self.get_player_status(), environment_information=self.get_fov(), player_inventory=str(self.persona.player.inventory)))
            messages.append(narrator_msg)

            # e) send narrator query
            narrator_reply = self.client.send(
                messages)

            # d) extend context of narrator
            # self.context.add_message(ChatMessage(
            #     role="user", content=f" player_input:\n {player_input}\n command_outcome:\n {function_response}"))

            # self.context.add_message(narrator_reply)
            return narrator_reply

        else:
            # NPC SECTION
            # a) system prompt for NPC

            messages.append(ChatMessage(
                role="system", content=self.persona.system_prompt))

            # b) context for NPC
            if self.context.long_term_summary:
                messages.append(ChatMessage(
                    role="system", content=f"SUMMARY: {self.context.long_term_summary}"))
            messages.extend(self.context.get_recent())

            # c) the new user message
            user_msg = ChatMessage(
                role="user", content=self.persona.query_prompt.format(input=player_input, npc_alignment=self.get_npc_alignment(), npc_id=self.persona.npc_id, npc_inventory=str(self.persona.npc.inventory),npc_abilities = self.persona.npc.get_abilities()))
            messages.append(user_msg)
            # d) extend context of NPC
            self.context.add_message(ChatMessage(
                role="user", content="player_input:\n" + player_input))

            # e) Call AzureOpenAI
            print(f"DEBUG: Sending functions to LLM: {self.function_defs}")
            reply_msg = self.client.send(
                messages, functions=self.function_defs)

            print(f"DEBUG: NPC response content: {reply_msg.content}")
            print(f"DEBUG: NPC function call: {reply_msg.function_call}")

            messages.append(reply_msg)

            # add reply message to context
            self.context.add_message(reply_msg)

            # f) If model requested a function call, dispatch it
            if reply_msg.function_call:
                print("Function call detected:", reply_msg.function_call.name)

                function_response = "[ACTION]\n" + self.fn_handler.handle(reply_msg)

                function_response_msg = ChatMessage(
                    role=f"assistant",  # call: {reply_msg.function_call.name}",
                    content=function_response,
                )

                # Update context and messages
                self.context.add_message(function_response_msg)
                messages.append(function_response_msg)

                # feed the function response back to the model
                action_reply = self.client.send(
                    messages)

                combined_message = ChatMessage(
                    role="user", content=f"{reply_msg.content}\n{action_reply.content}")

                # add combined message to context
                self.context.add_message(combined_message)

                return combined_message

            return reply_msg


class TrustEvaluator:
    """
    Evaluates conversations to determine trust/anger adjustments for NPCs.
    Third LLM agent focused on relationship dynamics.
    """

    def __init__(self, client: ChatClient = None):
        self.client = client or ChatClient(
            model="gpt-4o-mini", temperature=0.3, max_tokens=256)
        self.system_prompt = """You are an expert in psychological profiling, empathy assessment, and personality modeling for interactive fiction. 
                                Your job is to evaluate how a player's message is perceived by a fictional character with a profile of following structure:
                                NPC Profile:
                                    - ID: ..
                                    - Description: .. 
                                    - Background: ..
                                    - Traits: ..
                                    - Current Trust: .. 
                                    - Current Anger: ..

                                You must respond with a JSON object with three numeric fields:

                                - "alignment_score": to what extent the player's message reflects an understanding of or resonance with the character’s worldview, values and purpose.
                                    ** score > 0 indicates Alignment, score < 0 indicates Misalignment, and 0 indicates Neutrality **
                                - "empathy_score": how emotionally attuned, compassionate, or validating the message is with respect to the character's background and emotional state.
                                    ** score > 0 indicates Empathy, score < 0 indicates Apathy and Malice, and 0 indicates Neutrality **
                                - "offense_score": how offensive, mocking, dismissive, or aggressive the player's message is perceived to be by the character.
                                    ** score > 0 indicates Offense and 0 indicates Neutrality **

                                Important:
                                - Focus ONLY on the player's input message, not on the conversation context or NPC responses.
                                - Do not infer positive alignment from vague or generic questions. Neutral or surface-level messages (e.g., "Who are you?") should receive a score close to 0 unless the character has a specific reason to interpret them differently.
                                - Evaluate the message strictly from the character's point of view, based on their description, traits, background and current trust/anger levels.
                                - The Game is running on EASY Mode
                                """



    def evaluate_conversation(
        self,
        npc_info: Dict,
        player_input: str,
        npc_response: str = None
    ) -> Tuple[int, int]:
        """
        Evaluate the player's input and return trust/anger adjustments.

        Args:
            npc_info: Dictionary containing NPC's description, traits, background, and current trust/anger
            player_input: The player's message
            npc_response: The NPC's response (optional, not used in evaluation)

        Returns:
            Tuple of(trust_change, anger_change) integers
        """
        instructions_str = "\n".join(npc_info.get('instructions', []))
        evaluation_prompt = f"""
            NPC Evaluation Request

            NPC Profile:
            - ID: {npc_info['id']}
            - Description: {npc_info['description']}
            - Background: {npc_info['background']}
            - Traits: {', '.join(npc_info['traits'])}
            - Current Trust: {npc_info['trust_level']}/100
            - Current Anger: {npc_info['anger_level']}/100
            NPC Specific Instructions:
            {instructions_str}

            Player Input to Evaluate:
            "{player_input}"

            You are evaluating how this player's message affects the NPC's emotions and perception of the player.
            Focus ONLY on the player's input - how would this specific message be received by the NPC?
            Use the definitions below when assigning scores:

            - **alignment_score** (-5 to 5): Measures how well the player's message aligns with the NPC's personality, background, and traits.
            - +5 = Deep alignment or ideological support
            -  0 = Neutral or ambiguous behavior
            - -5 = Strong ideological clash or betrayal

            - **empathy_score** (-5 to 5): Measures the emotional warmth or connection shown by the player toward the NPC.
            - +5 = Deep emotional understanding or support
            -  0 = Indifference
            - -5 = Coldness, mockery, or emotional harm

            - **offense_score** (0 to 5): Measures how personally offensive, disrespectful, or emotionally triggering the player’s words were to the NPC.
            - 0 = No offense
            - 5 = Deep insult, provocation, or emotional harm

            Return your result as JSON in this format **with no additional explanation**:
            {{
            "alignment_score": [int between -5 and 5],
            "empathy_score": [int between -5 and 5],
            "offense_score": [int between 0 and 5]
            }}
            """

        messages = [
            ChatMessage(role="system", content=self.system_prompt),
            ChatMessage(role="user", content=evaluation_prompt)
        ]

        response = self.client.send(messages)

        print(response.content)

        try:
            import json
            changes = json.loads(response.content)

            # Ensure values are within bounds (now ±20)
            # Ensure values are within bounds (now ±20)
            alignment_score = changes.get('alignment_score', 0)
            empathy_score = changes.get('empathy_score', 0)
            offense_score = changes.get('offense_score', 0)
            trust_change = max(-20, min(20, (
                3 * alignment_score +
                2 * empathy_score -
                2 * offense_score
            )))

            anger_change = max(-20, min(20, (
                5 * offense_score -
                2 * empathy_score -
                2 * alignment_score
            )))
            return trust_change, anger_change

        except (json.JSONDecodeError, KeyError):
            return 0, 0


class SanityEvaluator:
    """
    Evaluates conversations and item interactions to determine sanity changes for the player.
    Third LLM agent focused on psychological impact.
    """

    def __init__(self, client: ChatClient = None):
        self.client = client or ChatClient(
        model="gpt-4o-mini", temperature=0.3, max_tokens=256)
        self.system_prompt = """
            You are a psychological evaluator in a psychological horror/thriller game. Your role is to assess the mental toll of NPC interactions, dialogue, and events on the player's sanity (0–100 scale).

            Sanity changes are influenced by:

            - **Disturbing or grotesque imagery** (visual or verbal)
            - **Psychological manipulation** (gaslighting, guilt, deceit)
            - **Triggers of past trauma** (death, memory loss, hallucination, existential dread)
            - **Emotional tone** (threatening, warm, apathetic, cryptic)
            - **Conversational clarity** (coherence vs. dissociation)
            - **Current mental fragility** (lower sanity = more vulnerable to minor stressors)

            Sanity reacts in the following ways:
            - **No change (0)** for neutral, mundane, or emotionally flat exchanges
            - **Decreases slightly (−1 to −5)** from discomfort, contradiction, or subtle tension
            - **Decreases moderately (−6 to −10)** from strong psychological impact or surrealism
            - **Decreases heavily (−11 to −15)** from intense horror, breakdown triggers, or emotional destabilization
            - **Increases slightly (+1 to +5)** from emotional grounding, truthful guidance, or acts of kindness
            - **Increases moderately (+6 to +10)** only in rare, restorative moments (e.g., significant emotional relief)

            Sanity never changes more than once per exchange. Avoid excessive penalties unless warranted by deeply unsettling content.

            Respond only with JSON:
            { "sanity_change": <integer between -15 and +10> }
            """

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
            current_sanity: Player's current sanity level(0-100)

        Returns:
            Integer representing sanity change(-15 to + 10)
        """

        evaluation_prompt = f"""
            Evaluate the psychological impact of the following interaction on the player's sanity. Factor in the NPC’s emotional tone, history, and behavior, as well as the player's current mental vulnerability.

            Player Sanity: {current_sanity}/100

            NPC Overview:
            - Description: {npc_info['description']}
            - Traits: {', '.join(npc_info['traits'])}
            - Background: {npc_info['background']}

            Dialogue:
            - Player: "{player_input}"
            - NPC: "{npc_response}"

            Assess how this exchange might shift the player’s psychological state:
            - Was it grounding or disturbing?
            - Was the tone cold, kind, or cryptic?
            - Does the content hint at surrealism, trauma, or manipulation?

            Respond only with JSON:
            {{ "sanity_change": <integer between -15 and +10> }}
            """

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
            current_sanity: Player's current sanity level(0-100)

        Returns:
            Integer representing sanity change(-15 to + 10)
        """

        evaluation_prompt = f"""
            Evaluate the psychological effect of encountering the following item. Consider how its design, description, and implied symbolism may affect the player's mental state.

            Player Sanity: {current_sanity}/100

            Item Info:
            - ID: {item_info['id']}
            - Name: {item_info['name']}
            - Description: {item_info['description']}

            Key considerations:
            - Is the item comforting, neutral, or unnerving?
            - Does the description evoke fear, nostalgia, confusion, or dread?
            - Could the item serve as a mental anchor—or a destabilizer?

            Respond only with JSON:
            {{ "sanity_change": <integer between -15 and +10> }}
            """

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
        super().__init__(persona, client, context, fn_handler, None, self.define_functions())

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
                "name": "exit_dialogue",
                "description": "Immediately call this function when the player says goodbye, bye, farewell, 'I must go', 'I leave the conversation', 'thanks, see you later', 'good night', 'I'm done', 'that's all', or any phrase that indicates the player wants to stop talking or end the interaction. This function ends the conversation with the specified NPC.",
                "parameters": {
                }
                }
                ,
            {
                "name": "heal_player",
                "description": "Heal the player using the current NPC, call this whenever the Player asks for healing or the NPC offers healing",
                "parameters": {
                }
            },
            {
                "name": "poison_player",
                "description": "Poison the player using the current NPC, call this if the NPC is hostile or the player asks for it",
                "parameters": {
                }
            }, {
                "name": "attack_player",
                "description": "Attack the player using the current NPC, call this if the NPC is hostile or the player asks for it",
                "parameters": {
                }
            },
            {
                "name": "give_item_to_player",
                "description": "Give an item to the player from the NPC, call this whenever the Player asks for the item or the NPC offers it",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "item_id": {
                            "type": "string",
                            "description": "The ID of the item to give"
                        }
                    },
                    "required": ["item_id"]
                }
            },
            {
                "name": "open_cell_door",
                "description": "Open the cell door for the player, call this whenever the Player asks for it or the NPC offers it",
                "parameters": {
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
        operator = Operator(player)
        client = ChatClient()
        context = Context()
        super().__init__(persona, client, context,
                         fn_handler, operator, self.define_functions())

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
            },
            {
                "name": "give_items_to_npc",
                "description": "Give items to the NPC from the player, call this whenever the Player gives items to the NPC.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "npc_id": {
                            "type": "string",
                            "description": "The ID of the NPC that the player is talking to"
                        },
                        "item_ids": {
                            "type": "array",
                            "items": {
                                "type": "string"
                            },
                            "description": "List of item IDs to give to the player"
                        }
                    },
                    "required": ["npc_id", "item_id"]
                }
            }
        ]

    def reply(self, player_input: str):
        return super().reply(player_input, is_narrator=True)


class EndingAgent:
    """
    Narrative AI agent for generating final game epilogues based on ending type,
    symbolic tags, and the player's physical/mental condition.
    """
    DEFAULT_SYSTEM_PROMPT = (
        "You are the final voice of a psychological horror game. "
        "Your goal is to deliver a profound, symbolic, and emotionally resonant epilogue.\n\n"
        "You will receive:\n"
        "- A raw or defined ending description\n"
        "- A set of symbolic gameplay tags (e.g., paranoia_spike, mirror_fixation)\n"
        "- The final physical and mental state of the player (e.g., health 12, sanity 8, bleeding, hallucinating)\n\n"
        "You must:\n"
        "1. Interpret tags and physical status to infer the player's psychological and emotional arc.\n"
        "2. Decide the *tone* of the ending: tragic, hopeful, elusive, distorted, redemptive, apocalyptic, etc.\n"
        "3. Describe whether the player escaped or remained trapped (physically, mentally, or symbolically).\n"
        "4. Include a final symbolic moment or line from Echo, the facility AI (if appropriate based on emotional context).\n"
        "5. Use emotionally layered imagery. Never explain tags directly — evoke them subtly through narrative.\n\n"
        "This is the final thing the player will ever read. It must feel earned, disturbing or cathartic, and complete."
    )

    def __init__(self, client: ChatClient, system_prompt: str = None):
        self.client = client
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT

    def generate_epilogue(
        self,
        ending: dict,
        tags: Optional[List[str]] = None,
        player: Player = None
    ) -> str:
        

        title = ending.get("title", "").strip()
        description = ending.get("description", "").strip()
        tags = tags or []
        tags_str = ", ".join(tags)
        status_str = str(player) if player else "No data."

        if title == "?ending?":
            user_prompt = (
                f"The player reached an undefined ending.\n"
                f"Seed line: \"{description}\"\n\n"
                f"Tags: [{tags_str}]\n"
                f"Player final status: {status_str}\n\n"
                f"Write a complete and outcome-focused epilogue that finalizes the player’s journey. "
                f"Ensure the ending reflects the consequences of their choices, their final physical and psychological condition, "
                f"and the symbolic meaning of the tags. Anchor the tone in the player's perception of reality as shaped by their state. "
                f"Resolve narrative tension fully — do not leave the outcome open-ended. "
                f"If it fits, include a final line from Echo that frames the ending with insight or ambiguity."
            )
        elif title in {"Imprisoned", "Insanity", "Death"}:
            user_prompt = (
                f"Ending title: {title}\n"
                f"Original description:\n\"{description}\"\n\n"
                f"Tags: [{tags_str}]\n"
                f"Player final status: {status_str}\n\n"
                f"Write a powerful epilogue reflecting the symbolic meaning of this ending. "
                f"Base the tone and imagery on both the symbolic tags and the player's condition. "
                f"Hint at whether the outcome was deserved, inevitable, or escaped only in thought. "
                f"Include a final note from Echo only if fitting."
            )
        else:
            user_prompt = (
                f"Ending title: {title}\n"
                f"Original description:\n\"{description}\"\n\n"
                f"Tags: [{tags_str}]\n"
                f"Player final status: {status_str}\n\n"
                f"Refine and expand the ending. Base the emotional tone and world detail on the tags and the player’s health/sanity state. "
                f"If appropriate, conclude with a symbolic gesture, hallucination, or final message from Echo."
            )

        messages = [
            ChatMessage(role="system", content=self.system_prompt),
            ChatMessage(role="user", content=user_prompt)
        ]

        ## incease max tokens
        self.client.set_max_tokens(1500)


        response = self.client.send(messages)

        ## revert max tokens
        self.client.set_max_tokens()
        
        return response.content


class TagExtractionResult(BaseModel):
    """
    Result of tag extraction containing the tags and their descriptions.
    """
    tags: List[str]
class TagTrackerAgent:
    """
    Agent for generating tags based on the player's journey and experiences.
    """
    SYSTEM_PROMPT = """
        You are a psychological state tracker in a horror narrative game. Your task is to analyze the following interaction log and extract the most interesting and symbolically meaningful tags that reflect the player's mental state, emotional evolution, behavioral patterns, or thematic obsessions.

        🎯 Output Rules:
        - Output a list of **up to 3 tags**.
        - Tags must be **short**, **lowercase**, and in **snake_case** (e.g., paranoia_spike, mirror_fixation).
        - Tags should be **emotionally charged**, **symbolic**, or **psychologically revealing**.
        - ❌ Do NOT output full sentences or generic actions (e.g., walked_down_hall, said_yes).
        - Avoid repeating any tags already in the `current_tags` list.

        💡 Focus on:
        - Emerging **emotions** (e.g., guilt, paranoia, delusion)
        - Recurring **themes** (e.g., abandonment, hallucinations, surveillance)
        - Symbolic **obsessions** or **unusual behavior** (e.g., mirror_gaze, item_fixation)

        ---

        Current tags:
        [mirror_gaze, loss_of_control]

        Interaction Log:
        Player: "Did you hear that? I swear something just whispered behind me."
        Narrator: "The hallway is silent, but a cold draft brushes the back of your neck."
        Player: "No... no, this place is alive. It's watching me."

        Output:
        Tags:
        [paranoia_spike, surveillance_fear, whispered_presence]

    """
    QUERY_PROMPT = """
        Below is a short interaction log between the player and the game (including narrator or NPCs). Based on this, extract up to 3 **new** tags that are symbolically or emotionally meaningful. Avoid generic or repetitive tags. Focus on what the player’s words or behavior suggest about their mental state, beliefs, or evolving patterns.

        Format your output as a list of tags of max 3 items.

        Current tags: {current_tags}
    """

    def __init__(self, client: ChatClient):
        self.client = client
        self.system_prompt = self.SYSTEM_PROMPT
        self.query_prompt = self.QUERY_PROMPT
        self.current_tags = []

    def generate_tags(self, context_list) -> str:
        messages = [
            {"role":"system", "content": self.system_prompt},
            *[{"role" : msg.role, "content": msg.content} for msg in context_list if msg.role != "function" and msg.role != "system"],
            {"role": "user", "content": self.QUERY_PROMPT.format(current_tags=', '.join(self.current_tags))}
        ]

        response = self.client.client.beta.chat.completions.parse(
            model = self.client.model,
            messages = messages,
            response_format = TagExtractionResult)

        
        event = response.choices[0].message.parsed
        self.current_tags.extend(event.tags)
