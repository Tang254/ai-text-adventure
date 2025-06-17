import json
from typing import List, Dict, Optional, TYPE_CHECKING

from backend.ai.chat_client import ChatClient, ChatMessage
from backend.ai.persona import Persona
from backend.ai.context import Context
from backend.ai.function_handler import FunctionCallHandler
from backend.ai.agents import NPCAgent
from backend.ai.trust_evaluator import TrustEvaluator


class DialogueManager:
    """
    Routes player inputs to the correct NPCAgent.
    """

    def __init__(self, agents: Dict[str, NPCAgent], function_handler: FunctionCallHandler = None):
        # Build a lookup map: npc_id → agent
        self.agents: Dict[str, NPCAgent] = agents
        self.fn_handler = function_handler
        self.trust_evaluator = TrustEvaluator()

    def find_agent(self, npc_id: str) -> NPCAgent:
        """Lookup agent by its persona.npc_id."""
        for agent_id, agent in self.agents.items():
            if agent_id == npc_id:
                return agent
        raise KeyError(f"No agent found with id={npc_id}")

    def ask(self, npc_id: str, player_input: str) -> ChatMessage:
        """
        Send `player_input` to the NPCAgent with `npc_id` and return its reply.
        Also evaluates the conversation for trust/anger changes.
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
            'traits': [trait.name.lower() for trait in agent.persona.npc.character_traits],
            'trust_level': agent.persona.npc.trust.current,
            'anger_level': agent.persona.npc.anger.current
        }
        
        # Evaluate conversation and get trust/anger changes
        trust_change, anger_change = self.trust_evaluator.evaluate_conversation(
            npc_info=npc_info,
            player_input=player_input,
            npc_response=response.content
        )
        print("eeee")
        print(trust_change)
        
        # Apply changes to NPC
        if trust_change != 0:
            agent.persona.npc.update_trust(trust_change)
        if anger_change != 0:
            agent.persona.npc.update_anger(anger_change)
            
        return response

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
