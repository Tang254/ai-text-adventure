from __future__ import annotations # For postponed evaluation of annotations to prevent circular imports
from typing import Callable, Dict, TYPE_CHECKING
if TYPE_CHECKING:
    from ai_text_adventure.ai.chat_client import ChatMessage

class FunctionCallHandler:
    """
    Receives any function_call requests from the LLM and dispatches to
    hard‐coded game logic functions that mutate GameState.
    """
    def __init__(self):
        self.registry: Dict[str, Callable] = {}

    def register(self, name: str, fn: Callable) -> None:
        """Make the function `fn` available under `name` for LLM function calls."""
        self.registry[name] = fn

    def handle(self, message: ChatMessage) -> None:
        """
        If `message.function_call` is set, lookup the function by name
        and invoke it with the provided arguments.
        """
        if message.function_call:
            fn_name = message.function_call["name"]
            args = message.function_call.get("arguments", {})
            if fn_name in self.registry:
                self.registry[fn_name](**args)
            else:
                raise KeyError(f"Function '{fn_name}' not registered.")
