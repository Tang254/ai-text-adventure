from typing import List, Optional
from openai import AzureOpenAI
import os


class ChatMessage:
    """
    A single message in the chat exchange.
    """
    def __init__(self, role: str, content: str, function_call: Optional[dict] = None):
        self.role = role          # "system" | "user" | "assistant"
        self.content = content
        self.function_call = function_call  # if the model requests a function call


class ChatClient:
    """
    Wraps the OpenAI Chat Completion API.
    """
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.model = model
        self.client = AzureOpenAI(api_version="2024-12-01-preview", azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"), azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"), api_key=os.getenv("AZURE_OPENAI_API_KEY"))

    def send(self, messages: List[ChatMessage]) -> ChatMessage:
        """
        Sends the full `messages` history to OpenAI and returns the assistant’s reply.
        """
        # TODO: translate ChatMessage → dict, call openai.ChatCompletion.create(...)
        # TODO: parse response into ChatMessage, including any function_call
        raise NotImplementedError