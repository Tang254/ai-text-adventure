from typing import List, Optional, Dict, TYPE_CHECKING
from openai import AzureOpenAI
import os
import threading

from dotenv import load_dotenv
load_dotenv()


class ChatMessage:
    """
    A single message in the chat exchange.
    """

    def __init__(self, role: str, content: str, function_call: Optional[dict] = None, name=None):
        self.role = role            # "system" | "user" | "assistant"
        self.content = content
        # holds {"name":..., "arguments":...} if provided
        self.function_call = function_call
        self.name = name

        if content is None:
            self.content = ""


class ChatClient:
    """
    Wraps the (Azure) OpenAI Chat Completion API.
    """

    def __init__(self, model: str = "gpt-4o-mini", temperature: float = 0.7, max_tokens: int = 512):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        print("Endpoint:", os.getenv("AZURE_OPENAI_ENDPOINT"))
        self.client = AzureOpenAI(api_version="2024-12-01-preview", azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
                                  azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"), api_key=os.getenv("AZURE_OPENAI_API_KEY"))
        
    def __getstate__(self):
        state = self.__dict__.copy()
        state.pop('client', None)  # exclude the client
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        self.client = AzureOpenAI(api_version="2024-12-01-preview", azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
                                  azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"), api_key=os.getenv("AZURE_OPENAI_API_KEY"))

    def set_max_tokens(self, max_tokens: int = 512) -> None:
        """
        Set the maximum number of tokens for the response.
        """
        self.max_tokens = max_tokens
        
    def send(self, messages: List[ChatMessage], functions: Optional[List[Dict]] = None, response_format: Optional[Dict] = None) -> ChatMessage:
        """
        Send the chat history (and optional function definitions) to Azure OpenAI,
        returning the assistant's ChatMessage (with any function_call attached).
        """
        # Convert our ChatMessage objects into the dicts Azure expects
        azure_messages = [
            {"role": m.role, "content": m.content, "name": m.name}
            for m in messages
        ]

        # Build request parameters
        params = {
            "model": self.model,
            "messages": azure_messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if functions:
            params["functions"] = functions
        if response_format:
            params["response_format"] = response_format
        # print(f"Sending request to openai: {params}")
        # Call the API
        response = self.client.chat.completions.create(**params)

        # Take the first choice
        choice = response.choices[0]
        msg = choice.message
        # print(msg.json)
        # Wrap and return
        return ChatMessage(
            role=msg.role,
            content=msg.content,
            function_call=getattr(msg, "function_call", None),
        )
