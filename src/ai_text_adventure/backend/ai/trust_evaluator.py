from typing import Dict, Tuple
from backend.ai.chat_client import ChatClient, ChatMessage

class TrustEvaluator:
    """
    A separate LLM agent that evaluates conversations and adjusts NPC trust/anger levels.
    """
    
    def __init__(self):
        self.client = ChatClient()
        self.system_prompt = """You are a trust and anger evaluator for NPCs in a game. Your job is to analyze conversations and determine how they affect NPC trust and anger levels.

Rules:
1. Return ONLY a JSON object with two integers: trust_change and anger_change
2. Trust changes range from -10 to +10
3. Anger changes range from -10 to +10
4. Base your evaluation on:
   - How well the player's response matches the NPC's personality
   - Whether the player is being respectful/helpful or disrespectful/harmful
   - The NPC's current trust/anger levels
   - The NPC's character traits and background

Example response format:
{
    "trust_change": 5,
    "anger_change": -2
}"""

    def evaluate_conversation(
        self,
        npc_info: Dict,
        player_input: str,
        npc_response: str
    ) -> Tuple[int, int]:
        """
        Evaluate a conversation exchange and return trust/anger adjustments.
        
        Args:
            npc_info: Dictionary containing NPC's traits, background, and current trust/anger
            player_input: The player's message
            npc_response: The NPC's response
            
        Returns:
            Tuple of (trust_change, anger_change) integers
        """
        # Format the evaluation prompt
        evaluation_prompt = f"""NPC Information:
ID: {npc_info['id']}
Description: {npc_info['description']}
Background: {npc_info['background']}
Traits: {', '.join(npc_info['traits'])}
Current Trust: {npc_info['trust_level']}/100
Current Anger: {npc_info['anger_level']}/100

Conversation:
Player: {player_input}
NPC: {npc_response}

Evaluate the conversation and return trust/anger changes."""

        # Send to LLM
        messages = [
            ChatMessage(role="system", content=self.system_prompt),
            ChatMessage(role="user", content=evaluation_prompt)
        ]
        
        response = self.client.send(messages)
        
        try:
            # Parse the response as JSON
            import json
            changes = json.loads(response.content)
            
            # Ensure values are within bounds
            trust_change = max(min(changes.get('trust_change', 0), 10), -10)
            anger_change = max(min(changes.get('anger_change', 0), 10), -10)
            
            return trust_change, anger_change
            
        except (json.JSONDecodeError, KeyError):
            # If parsing fails, return no change
            return 0, 0 