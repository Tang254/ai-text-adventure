from typing import Callable, Dict
from backend.ai.chat_client import ChatMessage
import json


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

    def handle(self, message: ChatMessage):
        """
        If `message.function_call` is set, lookup the function by name
        and invoke it with the provided arguments.
        """
        if message.function_call:
            fn_name = message.function_call.name
            args = message.function_call.arguments
            print("FUNCTION CALL DETECTED", fn_name, args)
            if not args:
                args = {}
            else:
                # String in dict
                args = json.loads(args)

            if fn_name in self.registry:
                print(f"DEBUG: Executing function {fn_name} with args: {args}")
                result = self.registry[fn_name](**args)
                print(f"DEBUG: Function {fn_name} returned: {result}")
                if not isinstance(result, str):
                    result = json.dumps(result)
                return result
            else:
                print(f"DEBUG: Function {fn_name} not found in registry")
                raise KeyError(f"Function '{fn_name}' not registered.")
        else:
            print(f"DEBUG: No function call in message")
            return ""
