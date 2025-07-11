import json
import threading
from typing import List, Dict, Optional, TYPE_CHECKING

from backend.ai.chat_client import ChatClient, ChatMessage
from backend.ai.persona import Persona
from backend.ai.context import Context
from backend.ai.function_handler import FunctionCallHandler
from backend.ai.agents import NPCAgent, TrustEvaluator, SanityEvaluator


class DialogueManager:
    """
    Manages dialogue between the player and NPCs, including trust/anger and sanity evaluation.
    """

    def __init__(self, agents: Dict[str, NPCAgent], fn_handler: FunctionCallHandler = None):
        # Build a lookup map: npc_id → agent
        self.agents: Dict[str, NPCAgent] = agents
        self.fn_handler = fn_handler

        # Create a shared ChatClient for all evaluators
        shared_client = ChatClient(
            model="gpt-4o-mini", temperature=0.3, max_tokens=256)
        self.trust_evaluator = TrustEvaluator(client=shared_client)
        self.sanity_evaluator = SanityEvaluator(client=shared_client)


    def __getstate__(self):
        state = self.__dict__.copy()
        state.pop('lock', None)  # safely remove lock
        return state


    def __setstate__(self, state):
        self.__dict__.update(state)
        self.lock = threading.RLock()  # recreate after loading

    def find_agent(self, npc_id: str) -> NPCAgent:
        """Lookup agent by its persona.npc_id."""
        for agent_id, agent in self.agents.items():
            if agent_id == npc_id:
                return agent
        raise KeyError(f"No agent found with id={npc_id}")

    def ask(self, npc_id: str, player_input: str, player_sanity: int = 100) -> ChatMessage:
        """
        Send `player_input` to the NPCAgent with `npc_id` and return its reply.
        Also evaluates the conversation for trust/anger and sanity changes.
        """
        agent = self.agents.get(npc_id)
        if not agent:
            raise KeyError(f"No NPC agent with id '{npc_id}'")

        # Get NPC's response
        response = agent.reply(player_input)

        # Get NPC info for evaluation
        npc_info = {
            'id': agent.persona.npc.id,
            'description': agent.persona.npc.description,
            'background': agent.persona.npc.background,
            'traits': [f"{trait.name.lower()}:{trait.description}" for trait in agent.persona.npc.character_traits],
            'trust_level': agent.persona.npc.trust.current,
            'anger_level': agent.persona.npc.anger.current,
            "instructions": agent.persona.specific_instructions
        }

        # Evaluate conversation for trust/anger changes
        trust_change, anger_change = self.trust_evaluator.evaluate_conversation(
            npc_info=npc_info,
            player_input=player_input,
            npc_response=response.content
        )

        # Evaluate conversation for sanity changes
        sanity_change = self.sanity_evaluator.evaluate_conversation(
            npc_info=npc_info,
            player_input=player_input,
            npc_response=response.content,
            current_sanity=player_sanity
        )

        return response.content, {
            "trust_change": trust_change,
            "anger_change": anger_change,
            "sanity_change": sanity_change
        }

    from backend.model.npc import NPC

    @classmethod
    def load_all(cls, npc_list: List[NPC], fn_handler: FunctionCallHandler = None) -> "DialogueManager":
        """
        Factory: read persona JSON, instantiate ChatClient, Context, FunctionHandler,
        and wire up one NPCAgent per NPC.
        """
        # 1) Load all system prompts

        # 2) Shared client and function handler
        client = ChatClient()
        if not fn_handler:
            fn_handler = FunctionCallHandler()

        # TODO: fn_handler.register("unlock_door", unlock_door_fn) etc.
        # DialogueManager.register_npc_functions(fn_handler=fn_handler)

        # 3) Build each NPCAgent
        print("Loading Agents...")
        npc_agents = {}
        for npc in npc_list:
            # TODO: call method from npc to get system prompt
            persona = Persona(npc)
            context = Context()
            npc_agents[npc.id] = NPCAgent(persona, client, context, fn_handler)

        return cls(npc_agents, fn_handler)

    """
    @staticmethod
    def register_npc_functions(fn_handler) -> None:
        
        # Expose hard-coded npc-logic functions to the LLM via the FunctionCallHandler.
        
        # fn_handler.register("adjust_trust", self.adjust_trust)
        # TODO: Add all the functions here in the same way that NPCs can invoke
        pass"""
