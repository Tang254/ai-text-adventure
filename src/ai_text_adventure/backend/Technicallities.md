# AI Textadventure - Technicalities

Language is python

## Frameworks to use
- streamlit (Frontend)
- flask (Backend)
- requests (Frontend to Backend)
- openai (Azure Interface)

Please build own Agent (LLM) class for Gamemaster to Azure communication.  
Do not use Langchain or other packages for this.

### Docu Azure OpenAI
[Docu Azure](https://learn.microsoft.com/en-us/azure/ai-services/openai/chatgpt-quickstart?tabs=keyless%2Ctypescript-keyless%2Cpython-new%2Ccommand-line&pivots=programming-language-python)

### Docu streamlit
[Docu streamlit](https://docs.streamlit.io/)

### Keys & Endpoint
Do not push the key for Azure nor the endpoint to the git repo.

## Backend & Frontend
The streamlit app should only contain the Frontend and communicate via REST API with the Backend.  
The API should be as simple as possible an well documented, so another group may connect their LLM Agent  
to it in phase 2 of the lab.  
The Backend should contain all the game logic, handle the whole data and the LLM Agents which create the immersion  
of your games. The streamlit app does not directly talk to the azure endpoint!  

## Good Luck & Have Fun
