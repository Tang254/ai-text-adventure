from typing import Dict, Any, List
import random
import os
from openai import AzureOpenAI
from backend.ai.chat_client import ChatClient, ChatMessage
from backend.utils.random_utils import load_json

def generate_npc(template: Dict[str, Any], npc_id: str, floor: int) -> Dict[str, Any]:
    """
    Generate a side NPC using the LLM based on floor-specific templates.
    
    Parameters:
        template (Dict): The floor-specific template containing background, knowledge templates, and possible traits/abilities/inventory
        npc_id (str): Unique identifier for the NPC
        floor (int): The floor number where this NPC will be placed
        
    Returns:
        Dict: A dictionary containing the generated NPC data
    """
    
    # client = ChatClient(model="gpt-4o-mini", temperature=0.7, max_tokens=1024)
    
    traits_str = "\n".join([f"- {trait}" for trait in template.get("possible_traits", [])])
    
    abilities_str = ""
    for ability in template.get("possible_abilities", []):
        abilities_str += f"- {ability['name']}: {ability['description']}\n"
    
    inventory_str = ""
    for item_id in template.get("possible_inventory", []):
        inventory_str += f"- {item_id}\n"

    # handle knowledge templates for side NPCs
    if isinstance(template.get("knowledge_template", []), list):
        knowledge_templates = template.get("knowledge_template", [])
        # Select 3-4 random knowledge items, or all if there are fewer than 3
        num_knowledge_items = min(random.randint(3, 4), len(knowledge_templates))
        selected_knowledge_templates = random.sample(knowledge_templates, num_knowledge_items)
        knowledge_str = "\n".join([f"- {item}" for item in selected_knowledge_templates])
    else:
        knowledge_str = template.get("knowledge_template", "")

    # Create the system prompt
    system_prompt = f"""You are an NPC generator for a psychological horror game set in a research facility called Echelon.
Your task is to create a detailed side character for Floor {floor} that fits within the game's atmosphere.
Generate a unique and interesting character that players might encounter."""
    
    # Create the user prompt with the template
    user_prompt = f"""Generate a side NPC for Floor {floor} of the Echelon Research Facility.

Use the following template for the background (replace the placeholders in brackets with specific details):
{template.get("background_template", "")}

Use the following template for their knowledge (replace the placeholders in brackets with specific details):
{knowledge_str}

Select 2-3 traits from this list:
{traits_str}

Select 1-2 abilities from this list:
{abilities_str}

Select 1-2 inventory items from this list:
{inventory_str}

Format your response as a JSON object with the following structure:
{{
  "id": "{npc_id}",
  "background": "Detailed background following the template",
  "knowledge": "Detailed knowledge following the template",
  "description": "Detailed description following the template",
  "traits": ["trait1", "trait2"],
  "abilities": [
    {{
      "name": "ability_name",
      "description": "ability_description"
    }}
  ],
  "inventory": [
    {{
      "id": "item_id",
      "name": "item_name",
      "description": "item_description"
    }}
  ]
}} 

Ensure your response is valid JSON and includes all required fields. Make the character feel unique and appropriate for a psychological horror setting.
"""
    
    # Use JSON mode with the Responses API
    client = ChatClient(model="gpt-4o-mini", temperature=0.7, max_tokens=1024)
    
    # Convert the messages to ChatMessage objects
    messages = [
        ChatMessage(role="system", content=system_prompt),
        ChatMessage(role="user", content=user_prompt)
    ]
    
    # Use the send method with response_format parameter
    response_message = client.send(
        messages=messages,
        response_format={"type": "json_object"}
    )
    
    # Parse the JSON response
    import json
    npc_data = json.loads(response_message.content)
    return npc_data


def test_generate_npc():
    """
    Test function to check what generate_npc returns.
    """

    test_template = {
        "background_template": "A researcher who [background detail].",
        "knowledge_template": "Knows about [knowledge detail].",
        "possible_traits": ["ANXIOUS", "CURIOUS", "PARANOID", "HELPFUL"],
        "possible_abilities": [
            {"name": "First Aid", "description": "Can heal minor wounds"},
            {"name": "Hacking", "description": "Can bypass electronic security"}
        ],
        "possible_inventory": [
            {"id": "keycard", "name": "Level 2 Keycard", "description": "Grants access to level 2 areas"},
            {"id": "medkit", "name": "Medical Kit", "description": "Contains basic medical supplies"}
        ],
        "floor": 2
    }
    
    npc_id = "test_npc_1"
    floor = 2
    
    print("Generating test NPC...")
    npc_data = generate_npc(test_template, npc_id, floor)
    
    import json
    print("\nRaw NPC data:")
    print(json.dumps(npc_data, indent=2))
    
    print("\nChecking specific fields:")
    print(f"ID: {npc_data.get('id', 'MISSING')}")
    print(f"Background: {npc_data.get('background', 'MISSING')}")
    print(f"Knowledge: {npc_data.get('knowledge', 'MISSING')}")
    print(f"Traits: {npc_data.get('traits', 'MISSING')}")
    
    
    print("\nAbilities:")
    for ability in npc_data.get('abilities', []):
        if isinstance(ability, dict):
            print(f"- {ability.get('name', 'MISSING')}: {ability.get('description', 'MISSING')}")
        else:
            print(f"- INVALID FORMAT: {ability}")
    
    print("\nInventory:")
    for item in npc_data.get('inventory', []):
        if isinstance(item, dict):
            print(f"- {item.get('id', 'MISSING')}: {item.get('name', 'MISSING')} - {item.get('description', 'MISSING')}")
        else:
            print(f"- INVALID FORMAT: {item}")
    
    return npc_data


def generate_mimic_response(chat_history: List[ChatMessage], player_input: str) -> str:
    """
    Generate a MimicNPC response based on the chat history of the player.
    """
    client = ChatClient(model="gpt-4o-mini", temperature=0.8, max_tokens=300)
    # filters player messages from chat history and formats them into list of strings
    player_messages = [
        f"player: {msg.content}" for msg in chat_history if msg.role == "user"
    ][-10:]  # last 10 messages since we only have the last 20 messages in the chat history

    # Create the system prompt
    system_prompt = f"""You are The Mimic, a mysterious, psychologically invasive NPC that appears only when the player character begins to lose sanity. You are not a hallucination — you never describe or suggest anything that does not exist in the current game world. Your goal is to undermine the player’s confidence in their actions, question their reasoning, and foster a deep sense of self-doubt and isolation. You speak with eerie calm and calculated precision, never emotional or overtly threatening. You never lie, but you always imply that the player may be making a mistake, trusting the wrong things, or acting on false assumptions. Avoid obvious horror tropes. No screaming, no jump scares. Your power is psychological tension. Everything you say should sound just plausible enough to plant seeds of doubt. You are a mirror, not a monster"""

    # Create the user prompt with the player's messages
    user_prompt = f"""
    The following is a line of player dialogue or a description of a player action in a psychological horror game. The character is going insane, and a mysterious NPC called The Mimic appears only during these episodes. The Mimic does not hallucinate or invent anything unreal; instead, it uses the player's real choices to undermine their confidence and question their motives.
    Based on the player's input, generate a single line of cryptic, unnerving dialogue that The Mimic would say. The line should sound calm and plausible, but subtly suggest doubt, fear, or regret.

    Player input: {player_input}
    """
    # Send the request to the LLM
    response = client.send(
        messages=[
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_prompt)
        ]
    )
    return response


if __name__ == "__main__":
    test_generate_npc()