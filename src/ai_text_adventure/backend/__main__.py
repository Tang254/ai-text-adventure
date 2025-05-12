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
from backend.model.map import GameMap


# for testubg
load_dotenv()

client = AzureOpenAI(api_version="2024-12-01-preview", azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
                     azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"), api_key=os.getenv("AZURE_OPENAI_API_KEY"))
messages = [{"role": "system",
             "content": "You are a dungeon master. Keep your answers short."}]
app = Flask(__name__)


@app.route("/api/start_engine", methods=["POST", "GET"])
def start_engine():
    return {"response": "Engine Started.", "role_response": "Narrator"}, 200


@app.route("/api/interact/<prompt>", methods=["POST", "GET"])
def interact(prompt: str):
    """
    Interact with the game engine using a prompt.
    """
    messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(
        model="gpt-35-turbo",
        messages=messages,
    )
    return {"response": response.choices[0].message.content, "role_response": "Narrator"}, 200


def main():

    app.run(debug=True)


if __name__ == "__main__":
    main()
