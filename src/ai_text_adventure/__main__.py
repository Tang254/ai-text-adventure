# from ai_text_adventure.core.engine import GameEngine
# from ai_text_adventure.core.gamestate import GameState
# from ai_text_adventure.ai.dialogue_manager import DialogueManager
# from ai_text_adventure.ai.function_handler import FunctionCallHandler
from dotenv import load_dotenv
from flask import Flask, request
import os

# for testubg
from openai import AzureOpenAI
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
