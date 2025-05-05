from typing import List
from ai_text_adventure.ai.npc_agent import NPCAgent
from ai_text_adventure.ai.chat_client import ChatMessage


class DialogueManager:
    """
    Routes player inputs to the correct NPCAgent.
    """
    def __init__(self, agents: List[NPCAgent]):
        self.agents = agents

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
        agent = self.find_agent(npc_id)
        return agent.reply(player_input)

    @staticmethod
    def load_all() -> "DialogueManager":
        """
        Factory to create all NPCAgents from data (e.g. persona templates & keys).
        """
        # TODO: read persona definitions from data_dir/, instantiate ChatClient & Context
        raise NotImplementedError