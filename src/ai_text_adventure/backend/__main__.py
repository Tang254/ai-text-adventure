# from backend.core.engine import GameEngine
# from backend.core.gamestate import GameState
# from backend.ai.dialogue_manager import DialogueManager
# from backend.ai.function_handler import FunctionCallHandler
# Add the src folder to the Python path
import sys
import os
from flask import Flask, request
from dotenv import load_dotenv
from openai import AzureOpenAI
from backend.core.engine import GameEngine


# for testubg
load_dotenv()

app = Flask(__name__)
engine = None


@app.route("/api/start_engine", methods=["POST", "GET"])
def start_engine():
    global engine
    engine = GameEngine.initialize()
    response, role_response, profiles = engine.process_input("")
    return {"response": response.replace('\n', '<br>'), "profiles": profiles, "role_response": role_response}, 200

    # for testing
    # response = engine.enter_dialogue("Idk what to put here?")
    # return {"response": response, "role_response": "NPC"}, 200


@app.route("/api/interact/<prompt>", methods=["POST", "GET"])
def interact(prompt: str):
    """
    Interact with the game engine using a prompt.
    """
    response, role_response, profiles = engine.process_input(prompt)
    return {"response": response.replace('\n', '<br>'), "profiles": profiles, "role_response": role_response}, 200


def main():

    app.run(debug=True)


if __name__ == "__main__":
    main()
