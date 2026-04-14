# AI Text Adventure

An experimental AI-driven text adventure built for a software project course at RWTH Aachen.

The project combines:
- a Flask backend for game state, world logic, and LLM-backed NPC behavior
- a Streamlit frontend for the playable UI
- Azure OpenAI for dialogue generation and several in-game evaluators

## Project Status

This repository reflects a student project / prototype rather than a polished production app.

What is currently true:
- the backend starts locally and responds on `http://127.0.0.1:5000`
- the frontend is designed to run through Streamlit
- the full game experience depends on valid Azure OpenAI credentials
- there is no full automated test suite yet

## Repository Layout

- `start.py`: starts backend and frontend together
- `src/ai_text_adventure/backend`: Flask API, game logic, resources, AI agents
- `src/ai_text_adventure/frontend`: Streamlit UI
- `src/ai_text_adventure/backend/resources`: JSON data for maps, items, NPCs, puzzles, and endings
- `docs`: class diagrams and project material

## Requirements

- Python 3.12 recommended
- Azure OpenAI deployment and API credentials

Install dependencies from:

```bash
pip install -r src/ai_text_adventure/requirements.txt
```

## Environment Setup

Create a file at `src/ai_text_adventure/.env` based on `src/ai_text_adventure/.env.example`.

Required variables:

```env
AZURE_OPENAI_ENDPOINT=...
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_DEPLOYMENT_NAME=...
```

## Running The Project

From the repository root:

```bash
python start.py
```

This will:
- start the Flask backend with `python -m backend`
- launch the Streamlit frontend with `python -m streamlit run frontend/__main__.py`

You can also start them separately:

```bash
cd src/ai_text_adventure
python -m backend
```

```bash
cd src/ai_text_adventure
python -m streamlit run frontend/__main__.py
```

## Notes And Limitations

- The game is not intended for production deployment.
- Saved games are stored locally under `src/ai_text_adventure/saved_games`.
- Some gameplay features rely directly on LLM responses, so behavior may vary across runs and deployments.
- This repository intentionally does not include real credentials.

## GitHub Cleanup Notes

Before publishing, make sure that:
- real `.env` files are not committed
- local save files are not committed
- generated cache files such as `__pycache__` are not committed

