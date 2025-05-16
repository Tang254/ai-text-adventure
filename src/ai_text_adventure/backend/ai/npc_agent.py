from typing import List, Dict, Optional, TYPE_CHECKING

from backend.ai.chat_client import ChatClient, ChatMessage
from backend.ai.persona import Persona
from backend.ai.context import Context
from backend.ai.function_handler import FunctionCallHandler


class NPCAgent:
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
        self.persona = persona
        self.client = client
        self.context = context
        self.fn_handler = fn_handler
        self.function_defs = function_defs or []

    def reply(self, player_input: str) -> ChatMessage:
        """
        - Add the player's message to history.
        - Build the chat payload: systemPrompt + recent context + this user input.
        - Call the LLM via ChatClient.send(...)
        - Append the assistant response to history.
        - Return the assistant ChatMessage.
        """
        # 1) Record player message
        user_msg = ChatMessage(
            role="user", content=self.persona.query_prompt.format(input=player_input))

        # 2) Build the message list
        messages: List[ChatMessage] = []
        # a) system prompt
        messages.append(ChatMessage(
            role="system", content=self.persona.system_prompt))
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
            self.fn_handler.handle(reply_msg)
            # (re-query the model for a follow-up admission ? )

        # extend short-term history with the user question (without query prompt formatting)
        self.context.add_message(ChatMessage(
            role="user", content=player_input))

        # 5) Record the assistant response
        self.context.add_message(reply_msg)

        return reply_msg
