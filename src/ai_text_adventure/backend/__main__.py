# from backend.core.engine import GameEngine
# from backend.core.gamestate import GameState
# from backend.ai.dialogue_manager import DialogueManager
# from backend.ai.function_handler import FunctionCallHandler
# Add the src folder to the Python path
import sys
import os
from flask import Flask, request, send_file
from dotenv import load_dotenv
from openai import AzureOpenAI
from backend.core.engine import GameEngine
from datetime import datetime

import base64

# for testubg
load_dotenv()

app = Flask(__name__)
engine = None



def encode_b64(buffer):
    buffer.seek(0)
    img_bytes = buffer.read()
    img_b64 = base64.b64encode(img_bytes).decode('utf-8')
    return img_b64

@app.route("/api/list_saved_games", methods=["POST", "GET"])
def list_saved_games():
    global engine
    try:
        saved_games = GameEngine.list_saved_games()
        return {"response": saved_games}, 200
    except Exception as e:
        { "error": str(e)}, 500

@app.route("/api/ping", methods=["GET"])
def ping():
    """
    Simple test route to check if the API is reachable.
    """
    return {"message": "pong"}, 200



@app.route("/api/start_engine", methods=["POST", "GET"])
def start_engine():
    global engine
    try:
        save_file = request.args.get("save_file", None)
        if not save_file:
            engine = GameEngine.initialize() 
            response, role_response, profiles, map_file, game_finished = engine.process_input("")
            map_file = encode_b64(map_file) if map_file else None
            return {"response": response, "profiles": profiles, "role_response": role_response, "map": map_file, "game_finsihed": game_finished}, 200
        else:
            engine = GameEngine.initialize(save_file=save_file)
            dialogue_history = engine.dialogue_history

            map_file = dialogue_history.get("map", None)

            ## reconstruct the game status
            last_event= engine.state.events.get("last_elevator_entered", None)
            last_event_triggered = last_event.triggered if last_event else False
            player_dead = engine.state.player.is_dead()
            player_isanity_broken = engine.state.player.sanity_bar.current <= 0
            game_finished = last_event_triggered or player_dead or player_isanity_broken

            dialogue_history["map"] = encode_b64(map_file) if map_file else None

            return {"response": dialogue_history, "game_finished": game_finished}, 200
    except Exception as e:
        print(e)
        return { "error": str(e)}, 500
    

    # for testing
    # response = engine.enter_dialogue("Idk what to put here?")
    # return {"response": response, "role_response": "NPC"}, 200

@app.route("/api/fetch_last_response", methods=["POST", "GET"])
def fetch_last_response():

    last_response_found = True
    response = role_response = profiles = map_file = game_finished = None

    try:
        if not engine: raise RuntimeError("DEAD_ENGINE")
        if engine.last_response:
            response, role_response, profiles, map_file, game_finished = engine.last_response
            map_file = encode_b64(map_file) if map_file else None
        else:
            last_response_found = False
    
        return {"response": response, "profiles": profiles, "role_response": role_response, "map": map_file, "game_finished": game_finished, "found": last_response_found}, 200

    except RuntimeError as e:
        return {"error": str(e)}, 500
    
    except Exception as e:
        print(e)
        return { "error": str(e)}, 500

@app.route("/api/interact/<prompt>", methods=["POST", "GET"])
def interact(prompt: str):
    """
    Interact with the game engine using a prompt.
    """
    try:
        if not engine: raise RuntimeError("DEAD_ENGINE")
        response, role_response, profiles, map_file, game_finished = engine.process_input(prompt)
        map_file = encode_b64(map_file) if map_file else None
        return {"response": response, "profiles": profiles, "role_response": role_response, "map": map_file, "game_finished": game_finished}, 200

    except RuntimeError as e:
        return {"error": str(e)}, 500
    except Exception as e:
        print(e)
        return { "error": str(e)}, 500


@app.route("/api/save_game", methods=["POST", "GET"])
def save_game():
    # Get current time
    try:
        now = datetime.now()
        safe_checkpoint = now.strftime("checkpoint_%Y-%m-%d_%H-%M-%S")
        res = engine.save_to(save_file=f"{safe_checkpoint}.pkl")
        return {"message": res}, 200
    
    except Exception as e:
        return { "error": str(e)}, 500

def main():

    app.run(debug=True, use_reloader = False)


if __name__ == "__main__":
    main()
