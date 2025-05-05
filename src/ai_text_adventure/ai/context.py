from typing import List

class Context:
    """
    Maintains short-term chat history and a long-term summary for an NPC.
    """
    def __init__(self, long_term_summary: str = ""):
        self.short_term_history: List[str] = []
        self.long_term_summary: str = long_term_summary

    def add_message(self, msg: str) -> None:
        """Append a new user or assistant message to the short-term history."""
        self.short_term_history.append(msg)

    def update_long_term(self) -> None:
        """
        Condense part of short-term history into the long-term summary
        """
        # TODO: implement summarization logic
        pass

    def get_recent(self, n: int) -> List[str]:
        """Return the last `n` messages from short-term history."""
        return self.short_term_history[-n:]