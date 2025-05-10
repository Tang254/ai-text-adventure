from __future__ import annotations # For postponed evaluation of annotations to prevent circular imports
import json
from typing import List, Dict, Optional, TYPE_CHECKING

from ai_text_adventure.ai.chat_client import ChatClient, ChatMessage
from ai_text_adventure.ai.persona import Persona
from ai_text_adventure.ai.context import Context
from ai_text_adventure.ai.function_handler import FunctionCallHandler
from ai_text_adventure.ai.npc_agent import NPCAgent

if TYPE_CHECKING:
    from ai_text_adventure.ai.npc_agent import NPCAgent
    from ai_text_adventure.ai.persona import Persona
    from ai_text_adventure.ai.context import Context
    from ai_text_adventure.ai.chat_client import ChatClient
    from ai_text_adventure.ai.function_handler import FunctionCallHandler

class DialogueManager:
    """
    Routes player inputs to the correct NPCAgent.
    """
    def __init__(self, agents: List[NPCAgent]):
        # Build a lookup map: npc_id → agent
        self.agents: Dict[str, NPCAgent] = {a.persona.npc_id: a for a in agents}

    def find_agent(self, npc_id: str) -> NPCAgent:
        """Lookup agent by its persona.npc_id."""
        for agent in self.agents:
            if agent.persona.npc_id == npc_id:
                return agent
        raise KeyError(f"No agent found with id={npc_id}")

    def ask(self, npc_id: str, player_input: str) -> ChatMessage:
        """
        Send `player_input` to the NPCAgent with `npc_id` and return its reply.
        """
        agent = self.agents.get(npc_id)
        if not agent:
            raise KeyError(f"No NPC agent with id '{npc_id}'")
        return agent.reply(player_input)

    @classmethod
    def load_all(
            cls,
            personas_path: str,
            function_defs: Optional[List[Dict]] = None,
    ) -> "DialogueManager":
        """
        Factory: read persona JSON, instantiate ChatClient, Context, FunctionHandler,
        and wire up one NPCAgent per NPC.
        """
        # 1) Load all system prompts
        with open(personas_path, "r") as f:
            persona_data = json.load(f)

        # 2) Shared client and function handler
        client = ChatClient()
        fn_handler = FunctionCallHandler()
        # TODO: fn_handler.register("unlock_door", unlock_door_fn) etc.

        # 3) Build each NPCAgent
        agents: List[NPCAgent] = []
        for npc_id, prompt in persona_data.items():
            pers = Persona(npc_id, prompt)
            ctx = Context()
            agents.append(NPCAgent(pers, client, ctx, fn_handler, function_defs))

        return cls(agents)
