from typing import Dict, Any, List
import random
import os
from openai import AzureOpenAI
from backend.ai.chat_client import ChatClient, ChatMessage
from backend.utils.random_utils import load_json

def generate_npc(template: Dict[str, Any], npc_id: str, floor: int, assigned_organ_containers: List[str] = None) -> Dict[str, Any]:
    """
    Generate a side NPC using the LLM based on floor-specific templates.
    
    Parameters:
        template (Dict): The floor-specific template containing background, knowledge templates, and possible traits/abilities/inventory
        npc_id (str): Unique identifier for the NPC
        floor (int): The floor number where this NPC will be placed
        assigned_organ_containers (List[str]): List of organ container IDs that have already been assigned to other NPCs
        
    Returns:
        Dict: A dictionary containing the generated NPC data
    """
    
    # client = ChatClient(model="gpt-4o-mini", temperature=0.7, max_tokens=1024)
    
    traits_str = "\n".join([f"- {trait}" for trait in template.get("possible_traits", [])])
    
    abilities_str = ""
    for ability in template.get("possible_abilities", []):
        abilities_str += f"- {ability['name']}: {ability['description']}\n"
    
    # Handle organ container distribution for floor 2
    if floor == 2 and assigned_organ_containers is not None:
        # Get all organ containers from the template
        all_organ_containers = [item for item in template.get("possible_inventory", []) 
                               if item.startswith("organ_container_")]
        
        # Find unassigned organ containers
        available_organ_containers = [item for item in all_organ_containers 
                                     if item not in assigned_organ_containers]
        
        if available_organ_containers:
            # Assign exactly one unassigned organ container
            selected_organ_container = random.choice(available_organ_containers)
            inventory_str = f"- {selected_organ_container}\n"
        else:
            # If all organ containers are assigned, assign a random one from all organ containers
            selected_organ_container = random.choice(all_organ_containers)
            inventory_str = f"- {selected_organ_container}\n"
    else:
        # For other floors or when not tracking assignments, select at most one item
        possible_items = template.get("possible_inventory", [])
        if possible_items:
            # Select exactly one item randomly
            selected_item = random.choice(possible_items)
            inventory_str = f"- {selected_item}\n"
        else:
            inventory_str = ""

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

{f"Select exactly this inventory item (this is a special assignment for Floor 2):{inventory_str}" if floor == 2 and inventory_str else f"Select 1-2 inventory items from this list (ONLY use items from this list, do not create new items):{inventory_str}" if inventory_str else "Do not assign any inventory items (the list is empty)."}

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

IMPORTANT VALIDATION RULES:
- For inventory items, ONLY use the exact item IDs provided in the inventory list above. Do not create new items or use items not in the list.
- For traits, ONLY use traits from the traits list provided above. Do not create new traits.
- For abilities, ONLY use abilities from the abilities list provided above. Do not create new abilities.
- For knowledge, ONLY use knowledge from the knowledge template provided above. Do not create new knowledge.
- If any list is empty, use an empty array [] for that field.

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
    
    # Validate and fix inventory items to ensure they only come from the template
    if "inventory" in npc_data:
        valid_items = template.get("possible_inventory", [])
        if valid_items:
            # Filter inventory to only include valid items
            filtered_inventory = []
            for item in npc_data["inventory"]:
                if isinstance(item, dict) and item.get("id") in valid_items:
                    filtered_inventory.append(item)
                elif isinstance(item, str) and item in valid_items:
                    # Convert string item to dict format
                    filtered_inventory.append({
                        "id": item,
                        "name": item.replace("_", " ").title(),
                        "description": f"A {item.replace('_', ' ')}"
                    })
            npc_data["inventory"] = filtered_inventory
        else:
            # If no valid items in template, ensure inventory is empty
            npc_data["inventory"] = []
    
    # Validate traits to ensure they only come from the template
    if "traits" in npc_data:
        valid_traits = template.get("possible_traits", [])
        if valid_traits:
            # Filter traits to only include valid ones
            filtered_traits = []
            for trait in npc_data["traits"]:
                if trait in valid_traits:
                    filtered_traits.append(trait)
            npc_data["traits"] = filtered_traits
        else:
            # If no valid traits in template, ensure traits is empty
            npc_data["traits"] = []
    
    # Validate abilities to ensure they only come from the template
    if "abilities" in npc_data:
        valid_abilities = template.get("possible_abilities", [])
        if valid_abilities:
            # Create a lookup for valid ability names
            valid_ability_names = [ability.get("name") for ability in valid_abilities if isinstance(ability, dict)]
            
            # Filter abilities to only include valid ones
            filtered_abilities = []
            for ability in npc_data["abilities"]:
                if isinstance(ability, dict) and ability.get("name") in valid_ability_names:
                    # Find the matching valid ability to get the correct description
                    for valid_ability in valid_abilities:
                        if valid_ability.get("name") == ability.get("name"):
                            filtered_abilities.append(valid_ability)
                            break
            npc_data["abilities"] = filtered_abilities
        else:
            # If no valid abilities in template, ensure abilities is empty
            npc_data["abilities"] = []
    
    # Validate knowledge to ensure it follows the template structure
    if "knowledge" in npc_data:
        knowledge_template = template.get("knowledge_template", "")
        if isinstance(knowledge_template, list):
            # For list-based knowledge templates, ensure the knowledge is one of the valid options
            valid_knowledge_items = knowledge_template
            npc_knowledge = npc_data["knowledge"]
            
            # Check if the generated knowledge contains any of the valid knowledge items
            # This is more flexible as the LLM might combine or rephrase the knowledge
            if not any(valid_item.lower() in npc_knowledge.lower() for valid_item in valid_knowledge_items):
                # If no valid knowledge found, use a random valid item
                if valid_knowledge_items:
                    npc_data["knowledge"] = random.choice(valid_knowledge_items)
                else:
                    npc_data["knowledge"] = ""
        # For string-based knowledge templates, we can't easily validate, so we keep as-is
    
    return npc_data


def test_generate_npc(num_npcs: int = 1, floor_id: int = None):
    """
    Test function to check what generate_npc returns using real templates from NPC.json.
    
    Args:
        num_npcs: Number of NPCs to generate (default: 1)
        floor_id: Specific floor to test (1, 2, or 3). If None, tests all floors.
    """
    import json
    import os
    
    # Load templates from NPC.json
    npc_json_path = os.path.join(os.path.dirname(__file__), '../resources/NPC.json')
    with open(npc_json_path, 'r', encoding='utf-8') as f:
        npc_data = json.load(f)
    
    side_npc_templates = npc_data.get("side_npc_templates", [])
    
    if not side_npc_templates:
        print("No side NPC templates found in NPC.json")
        return None
    
    # Filter templates by floor if specified
    if floor_id is not None:
        side_npc_templates = [t for t in side_npc_templates if t.get("floor") == floor_id]
        if not side_npc_templates:
            print(f"No templates found for floor {floor_id}")
            return None
    
    # Test with each floor template
    for template in side_npc_templates:
        floor = template.get("floor", 1)
        
        print(f"\n{'='*50}")
        print(f"Testing Floor {floor} Template:")
        print(f"Generating {num_npcs} NPC(s)")
        print(f"{'='*50}")
        
        # Track assigned organ containers for floor 2
        assigned_organ_containers = [] if floor == 2 else None
        
        for i in range(num_npcs):
            npc_id = f"test_npc_floor_{floor}_{i+1}"
            print(f"\n--- NPC {i+1}/{num_npcs} ---")
            print(f"NPC ID: {npc_id}")
            
            try:
                npc_data = generate_npc(template, npc_id, floor, assigned_organ_containers)
                
                # Update assigned organ containers for floor 2
                if floor == 2 and assigned_organ_containers is not None:
                    for item in npc_data.get('inventory', []):
                        if isinstance(item, dict) and item.get('id', '').startswith('organ_container_'):
                            assigned_organ_containers.append(item['id'])
                        elif isinstance(item, str) and item.startswith('organ_container_'):
                            assigned_organ_containers.append(item)
                
                print("\nRaw NPC data:")
                print(json.dumps(npc_data, indent=2))
                
                print("\nChecking specific fields:")
                print(f"ID: {npc_data.get('id', 'MISSING')}")
                print(f"Background: {npc_data.get('background', 'MISSING')}")
                print(f"Knowledge: {npc_data.get('knowledge', 'MISSING')}")
                print(f"Description: {npc_data.get('description', 'MISSING')}")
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
                        
            except Exception as e:
                print(f"Error generating NPC {i+1} for floor {floor}: {e}")
                import traceback
                traceback.print_exc()
    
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
    test_generate_npc(num_npcs=4, floor_id=2)