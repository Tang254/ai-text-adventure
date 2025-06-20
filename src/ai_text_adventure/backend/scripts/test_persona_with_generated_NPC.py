import json
import argparse
import os
from backend.ai.generate_npc import generate_npc
from backend.model.npc import NPC
from backend.model.traits import CharacterTrait
from backend.model.ability import Ability
from backend.ai.persona import Persona
from backend.utils.random_utils import load_json
from backend.ai.chat_client import ChatClient, ChatMessage
from backend.model.item import load_items
from backend.ai.agents import TrustEvaluator, SanityEvaluator

def test_persona_with_floor_npc(floor=None, use_key_npc=None, npc_index=None, output_file=None):
    """
    Test the Persona class with an NPC from a specific floor.
    
    Parameters:
        floor (int): The floor number (1, 2, or 3)
        use_key_npc (bool): Whether to use a key NPC or generate a side NPC
        npc_index (int): Index of the NPC to use (for key NPCs)
        output_file (str): Path to the output file (if None, prints to console)
    
    Returns:
        tuple: (npc, persona) - The created NPC and Persona objects
    """
    # Create a list to store output messages
    output_messages = []
    
    def log(message):
        """Helper function to log messages to either file or console"""
        if output_file:
            output_messages.append(message)
        else:
            print(message)
    
    # Make sure items are loaded
    load_items("items.json")
    
    # If no floor is specified, show selection menu
    if floor is None or use_key_npc is None:
        print("Which NPC would you like to test?")
        print("1. Ann Vire (Floor 2)")
        print("2. Dr. Elias Vire (Floor 3)")
        print("3. Echo (Floor 1)")
        print("4. Generate a side NPC for Floor 1")
        print("5. Generate a side NPC for Floor 2")
        print("6. Generate a side NPC for Floor 3")
        
        choice = input("Enter choice (1-6): ")
        
        # Map choice to floor, key_npc, and index
        npc_mapping = {
            "1": (2, True, 0),  # Ann Vire on Floor 2
            "2": (3, True, 0),  # Dr. Elias Vire on Floor 3
            "3": (1, True, 0),  # Echo on Floor 1
            "4": (1, False, 0),  # Generate side NPC for Floor 1
            "5": (2, False, 0),  # Generate side NPC for Floor 2
            "6": (3, False, 0),  # Generate side NPC for Floor 3
        }
        
        # Opening dialogues for each NPC
        opening_dialogues = {
            "1": "The small girl looks up from her doll, her eyes unnaturally bright. \"Have you come to play with me? Or perhaps... to offer a gift?\"",
            "2": "Dr. Vire doesn't look up. \"Back already? I expected sedation to last longer.\"",
            "3": "The terminal flickers to life. \"FACILITY INTERFACE ECHO ONLINE.\"",
            "4": "A side NPC from Floor 1 approaches you...",
            "5": "A side NPC from Floor 2 approaches you...",
            "6": "A side NPC from Floor 3 approaches you..."
        }
        
        if choice not in npc_mapping:
            print("Invalid choice. Defaulting to Ann Vire.")
            floor, use_key_npc, npc_index = 2, True, 0
            choice = "1"
        else:
            floor, use_key_npc, npc_index = npc_mapping[choice]
            
        # Store the choice for later use with opening dialogue
        selected_choice = choice
    else:
        selected_choice = None
    
    # Load NPC data from the JSON file
    npc_data = load_json("NPC.json", write=False)
    
    if use_key_npc:
        # Use a key NPC from the specified floor
        key_npcs = [npc for npc in npc_data.get("key_npcs", []) if npc.get("floor") == floor]
        
        if not key_npcs:
            log(f"No key NPCs found for floor {floor}")
            return None, None
            
        if npc_index >= len(key_npcs):
            log(f"NPC index {npc_index} out of range. Using index 0 instead.")
            npc_index = 0
            
        selected_npc_data = key_npcs[npc_index]
        log(f"Using key NPC: {selected_npc_data.get('id')}")
        
        # Create NPC object from the key NPC data
        traits = CharacterTrait.get_trait_by_names(
            [trait.upper() for trait in selected_npc_data.get("traits", [])]
        )
        
        abilities = [
            Ability(a["name"], a["description"])
            for a in selected_npc_data.get("abilities", [])
        ]
        
        npc = NPC(
            id=selected_npc_data.get("id"),
            description=selected_npc_data.get("description", ""),
            background=selected_npc_data.get("background", ""),
            knowledge=selected_npc_data.get("knowledge", ""),
            character_traits=traits,
            abilities=abilities,
            is_key_npc=True,
            floor=floor
        )
        
        # Add inventory items
        if "inventory" in selected_npc_data:
            for item_id in selected_npc_data["inventory"]:
                npc.inventory.add_item_from_dict(item_id)
                
    else:
        # Generate a side NPC using the template for the specified floor
        templates = [t for t in npc_data.get("side_npc_templates", []) if t.get("floor") == floor]
        
        if not templates:
            log(f"No side NPC templates found for floor {floor}")
            return None, None
            
        template = templates[0]
        npc_id = f"test_side_npc_floor_{floor}"
        
        log(f"Generating side NPC for floor {floor}...")
        generated_npc_data = generate_npc(template, npc_id, floor)
        
        # Create NPC object from the generated data
        traits = CharacterTrait.get_trait_by_names(
            [trait.upper() for trait in generated_npc_data.get("traits", [])]
        )
        
        abilities = [
            Ability(a["name"], a["description"])
            for a in generated_npc_data.get("abilities", [])
        ]
        
        npc = NPC(
            id=npc_id,
            description=generated_npc_data.get("description", ""),
            background=generated_npc_data.get("background", ""),
            knowledge=generated_npc_data.get("knowledge", ""),
            character_traits=traits,
            abilities=abilities,
            is_key_npc=False,
            floor=floor
        )
        
        # Add inventory items
        if "inventory" in generated_npc_data:
            for item_id in generated_npc_data["inventory"]:
                npc.inventory.add_item_from_dict(item_id)
    
    # Create a Persona for the NPC
    log("\nCreating Persona for the NPC...")
    persona = Persona(npc=npc)
    
    # Log NPC details
    log("\n===== NPC DETAILS =====")
    log(f"ID: {npc.id}")
    log(f"Floor: {npc.floor}")
    log(f"Is Key NPC: {npc.is_key_npc}")
    log(f"Description: {npc.description}")
    log(f"Background: {npc.background[:150]}..." if len(npc.background) > 150 else f"Background: {npc.background}")
    log(f"Knowledge: {npc.knowledge[:150]}..." if len(npc.knowledge) > 150 else f"Knowledge: {npc.knowledge}")
    
    log("\nTraits:")
    if npc.character_traits:
        for trait in npc.character_traits:
            log(f"- {trait.name}: {trait.description[:50]}...")
    else:
        log("No traits defined")
    
    log("\nAbilities:")
    if npc.abilities:
        for ability in npc.abilities:
            log(f"- {ability.name}: {ability.description}")
    else:
        log("No abilities defined")
    
    log("\nInventory:")
    if npc.inventory.items:
        for item in npc.inventory.items:
            log(f"- {item.id}: {item.name} - {item.description}")
    else:
        log("No items in inventory")
    
    # Start interactive conversation if running in interactive mode
    if selected_choice is not None:
        # Display opening dialogue based on choice
        opening_dialogues = {
            "1": "The small girl looks up from her doll, her eyes unnaturally bright. \"Have you come to play with me? Or perhaps... to offer a gift?\"",
            "2": "Dr. Vire doesn't look up. \"Back already? I expected sedation to last longer.\"",
            "3": "The terminal flickers to life. \"FACILITY INTERFACE ECHO ONLINE.\"",
            "4": "A side NPC from Floor 1 approaches you...",
            "5": "A side NPC from Floor 2 approaches you...",
            "6": "A side NPC from Floor 3 approaches you..."
        }
        
        print("\n=== Begin Conversation ===")
        print(f"\n{npc.id}: {opening_dialogues.get(selected_choice, 'Hello there.')}")
        print(f"\nYou are now talking to {npc.id}. Type 'exit' to end the conversation.")
        print("Type 'stats' to see current trust/anger levels and sanity.")
        
        # Initialize chat client for NPC responses
        client = ChatClient()
        
        # Create shared client for evaluators
        shared_client = ChatClient(model="gpt-4o-mini", temperature=0.3, max_tokens=256)
        trust_evaluator = TrustEvaluator(client=shared_client)
        sanity_evaluator = SanityEvaluator(client=shared_client)
        
        # Initialize player sanity (for testing purposes)
        player_sanity = 100
        
        while True:
            # Get user input
            user_input = input("\nYou: ")
            
            # Check if user wants to exit
            if user_input.lower() == 'exit':
                print("\nEnding conversation.")
                break
                
            # Check if user wants to see stats
            if user_input.lower() == 'stats':
                print(f"\nCurrent Trust: {npc.trust.current}/{npc.trust.max}")
                print(f"Current Anger: {npc.anger.current}/{npc.anger.max}")
                print(f"Current Sanity: {player_sanity}/100")
                continue
            
            # Get NPC alignment (trust and anger levels)
            npc_alignment = "\n".join([
                f"Trust: {npc.trust.current}/{npc.trust.max}",
                f"Anger: {npc.anger.current}/{npc.anger.max}"
            ])
            
            # Format the query with the user input and NPC alignment
            formatted_query = persona.query_prompt.format(
                input=user_input,
                npc_alignment=npc_alignment
            )
            
            # Send the query to the LLM using ChatMessage objects
            messages = [
                ChatMessage(role="system", content=persona.system_prompt),
                ChatMessage(role="user", content=formatted_query)
            ]
            
            response = client.send(messages)
            
            # Display the NPC's response
            print(f"\n{npc.id}: {response.content}")
            
            # Evaluate the conversation for trust/anger changes
            npc_info = {
                'id': npc.id,
                'description': npc.description,
                'background': npc.background,
                'traits': [trait.name.lower() for trait in npc.character_traits],
                'trust_level': npc.trust.current,
                'anger_level': npc.anger.current
            }
            
            trust_change, anger_change = trust_evaluator.evaluate_conversation(
                npc_info=npc_info,
                player_input=user_input,
                npc_response=response.content
            )
            
            # Evaluate the conversation for sanity changes
            sanity_change = sanity_evaluator.evaluate_conversation(
                npc_info=npc_info,
                player_input=user_input,
                npc_response=response.content,
                current_sanity=player_sanity
            )
            
            # Apply changes
            if trust_change != 0:
                npc.update_trust(trust_change)
                print(f"\n[Trust changed by {trust_change:+d}]")
            if anger_change != 0:
                npc.update_anger(anger_change)
                print(f"[Anger changed by {anger_change:+d}]")
            if sanity_change != 0:
                player_sanity = max(0, min(100, player_sanity + sanity_change))
                print(f"[Sanity changed by {sanity_change:+d}]")
    
    return npc, persona

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test Persona with NPCs from different floors")
    parser.add_argument("--floor", type=int, choices=[1, 2, 3], default=None, 
                        help="Floor number (1, 2, or 3)")
    parser.add_argument("--key", action="store_true", default=None,
                        help="Use a key NPC instead of generating a side NPC")
    parser.add_argument("--index", type=int, default=0, 
                        help="Index of the key NPC to use (if --key is specified)")
    parser.add_argument("--output", type=str, default=None,
                        help="Path to output file (if not specified, prints to console)")
    
    args = parser.parse_args()
    
    test_persona_with_floor_npc(
        floor=args.floor, 
        use_key_npc=args.key, 
        npc_index=args.index,
        output_file=args.output
    )