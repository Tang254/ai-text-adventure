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


@app.route("/api/start_engine", methods=["POST", "GET"])
def start_engine():
    global engine
    engine = GameEngine.initialize()
    response, role_response, profiles, map_file = engine.process_input("")
    map_file = encode_b64(map_file) if map_file else None
    return {"response": response, "profiles": profiles, "role_response": role_response, "map": map_file}, 200

    # for testing
    # response = engine.enter_dialogue("Idk what to put here?")
    # return {"response": response, "role_response": "NPC"}, 200


@app.route("/api/interact/<prompt>", methods=["POST", "GET"])
def interact(prompt: str):
    """
    Interact with the game engine using a prompt.
    """
    response, role_response, profiles, map_file = engine.process_input(prompt)
    map_file = encode_b64(map_file) if map_file else None
    return {"response": response, "profiles": profiles, "role_response": role_response, "map": map_file}, 200


def main():

    app.run(debug=True)


if __name__ == "__main__":
    main()
