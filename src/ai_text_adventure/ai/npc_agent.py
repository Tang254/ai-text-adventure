from ai_text_adventure.ai.persona import Persona
from ai_text_adventure.ai.context import Context
from ai_text_adventure.ai.chat_client import ChatClient, ChatMessage

class NPCAgent:
    """
    A self‐contained chat agent for one NPC.
    """
    def __init__(self, persona: Persona, client: ChatClient, context: Context):
        self.persona = persona
        self.client = client
        self.context = context

    def reply(self, player_input: str) -> ChatMessage:
        """
        - Add the player's message to history.
        - Build the chat payload: systemPrompt + recent context + this user input.
        - Call the LLM via ChatClient.send(...)
        - Append the assistant response to history.
        - Return the assistant ChatMessage.
        """
        # TODO: implement message construction & API call
        raise NotImplementedError