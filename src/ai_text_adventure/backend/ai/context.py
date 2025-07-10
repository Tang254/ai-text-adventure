from typing import List, Dict, TYPE_CHECKING

from backend.ai.chat_client import ChatMessage


class Context:
    """
    Maintains short‐term chat history and an optional long‐term summary.
    """

    def __init__(self, long_term_summary: str = ""):
        self.short_term_history: List[ChatMessage] = []
        self.long_term_summary = long_term_summary

    def add_message(self, message: ChatMessage) -> None:
        """Record a new ChatMessage (user or assistant)."""
        self.short_term_history.append(message)
        # Keep only the last N messages to stay under token limits
        if len(self.short_term_history) > 20:
            self.short_term_history.pop(0)

    def get_recent(self, num = None) -> List[ChatMessage]:
        """Return the recent ChatMessage objects for the next API call."""
        if num:
            return self.short_term_history[-num:].copy()
        return self.short_term_history.copy()

    def update_long_term(self, summarization_fn=None) -> None:
        """
        (Optional) Condense short_term_history into long_term_summary
        using an LLM call or other summarization_fn.
        """
        if summarization_fn and self.short_term_history:
            texts = [m.content for m in self.short_term_history]
            self.long_term_summary = summarization_fn(texts)
            self.short_term_history.clear()
