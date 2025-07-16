import streamlit as st
import requests
import base64
from io import BytesIO
import os
from PIL import Image
import time

st.set_page_config(layout="wide")


### MAIN GAME LOGIC ###
def is_api_reachable(url: str, timeout: float = 5.0) -> bool:
    try:
        response = requests.get(url, timeout=timeout)
        return response.status_code == 200
    except requests.RequestException as e:
        print(f"API is not reachable: {e}")
        return False
    
def add_space(side_bar=False):
    """
    Inserts a line break in the Streamlit app for spacing.
    """
    if side_bar:
        st.sidebar.markdown("<br>", unsafe_allow_html=True)
    else:
        st.markdown("<br>", unsafe_allow_html=True)


def load_css(css_file_path: str, font_file_path: str):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    css_path = os.path.join(current_dir, css_file_path)
    font_path = os.path.join(current_dir, font_file_path)

    # Read and encode font
    with open(font_path, "rb") as font_file:
        font_data = font_file.read()
    font_base64 = base64.b64encode(font_data).decode()

    # Read CSS and inject base64 font data
    with open(css_path, "r") as css_file:
        css = css_file.read().replace("{font_base64}", font_base64)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    # Hide the default hidden button
    hide_button_css = """
        <style>
        button[aria-label=\"Hidden Button\"] {
            display: none;
        }
        </style>
    """
    st.markdown(hide_button_css, unsafe_allow_html=True)

def show_message_center(message):
    html = """
                <style>
                .overlay-text {{
                    position: fixed;
                    top: 50%;
                    left: 50%;
                    transform: translate(-50%, -50%);
                    z-index: 9999;
                    font-size: 2em;
                    color: #6a0dad;
                    background-color: rgba(0, 0, 0, 0.7);
                    padding: 20px 40px;
                    border-radius: 10px;
                    text-align: center;
                }}
                </style>

                <div class="overlay-text">
                    {msg}
                </div>
                """.format(msg=message)
    st.markdown(html, unsafe_allow_html=True)
            
# Load styling
load_css("css/style.css", "fonts/Cardo-Bold.ttf")

# Initialize session state variables
st.session_state.setdefault("query_button_label", "Manifest")
st.session_state.setdefault("chat", [])
st.session_state.setdefault("engine_started", False)
st.session_state.setdefault("show_history", False)
st.session_state.setdefault("latest_map", None)


# Initialize session state"

if st.session_state.get("clear_text", False):
    st.session_state.user_input = ""
    st.session_state.clear_text = False

if "game_started" not in st.session_state:
    st.session_state.game_started = False

if "game_loaded" not in st.session_state:
    st.session_state.game_loaded = False

if "engine_started" not in st.session_state:
    st.session_state.engine_started = False
if "engine_online" not in st.session_state:
    st.session_state.engine_online = False

if "selected_save_file" not in st.session_state:
    st.session_state.selected_save_file = None

if "show_load_menu" not in st.session_state:
    st.session_state.show_load_menu = False

if "file_to_load" not in st.session_state:
    st.session_state.file_to_load = False

if "enter_game" not in st.session_state:
    st.session_state.enter_game = False

if "game_finished" not in st.session_state:
    st.session_state.game_finished = False



def show_online_status(status):
     # 🟢 Engine status in sidebar
    status_color = "green" if st.session_state.engine_online else "red"
    status_label = "🟢 Online" if st.session_state.engine_online else "🔴 Offline"
    status.markdown(f"<span style='color:{status_color}; font-weight:bold;'>{status_label}</span>", unsafe_allow_html=True)

if not st.session_state.engine_started:
    st.markdown("""
        <style>

        section[data-testid="stSidebar"] {
            min-width: 150px;
            max-width: 150px;
            background-color: black !important; /* Example: dark gray */ 

        }
        </style>
    """, unsafe_allow_html=True)
    status = st.sidebar.empty()
    

 # 🧱 Centered title & buttons
if not st.session_state.game_started and not st.session_state.game_loaded:

    with st.container():
        st.markdown("<br>"*5, unsafe_allow_html=True)
        st.markdown("<h1 class='title'>Ascent into Freedom: Secret Laboratory</h1>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    
    # Create an empty container and assign it the class to center children
    if is_api_reachable("http://127.0.0.1:5000/api/ping"):
        st.session_state.engine_online = True
        show_online_status(status)
    else:
        st.session_state.engine_online = False
        show_online_status(status)
        time.sleep(5)

        st.markdown("""
            <div style='display: flex; flex-direction: column; justify-content: flex-end; align-items: center; height: 10vh; margin-bottom: 0px !important; paddingn-bottom: 0px !important;'>
                <p style='font-size:1.2em;'> Game Server Offline. </p>
            </div>""", unsafe_allow_html=True)
        st.rerun()

    with st.container():

        start_disabled = not st.session_state.engine_online
        load_disabled = not st.session_state.engine_online

        col1, col2, col3 = st.columns([4, 2.5, 4])
        with col2:
             # 🔁 Handle button actions
            if not st.session_state.game_started and st.button("New Game", disabled=start_disabled, use_container_width=True) and st.session_state.engine_online:
                st.session_state.game_loaded = False
                st.session_state.game_started = True
                st.rerun()

            if not st.session_state.game_loaded and (st.button("Load Game", disabled=load_disabled, use_container_width=True) or st.session_state.selected_save_file) and st.session_state.engine_online:
                # 1. Fetch the list of save files from your API
                api_url = "http://127.0.0.1:5000/api/list_saved_games"
                try:
                    resp = requests.get(api_url)
                    resp.raise_for_status()
                    save_files = resp.json().get("response", [])
                except Exception as e:
                    save_files = []
                    st.warning("Could not fetch save files.")

                # 2. Show dropdown if saves exist
                if save_files:
                    selected_save = st.selectbox("Choose a save file to load:", save_files, key="save_select")
                    st.session_state.selected_save_file = selected_save

                    if st.button("Load Selected Save", use_container_width=True):
                        st.session_state.game_loaded = True  # now we're good to go
                        st.session_state.game_started = False
                        st.session_state.file_to_load = st.session_state.selected_save_file
                        st.session_state.selected_save_file = None
                        st.rerun()
                            

                else:
                    st.info("No save files found.")

# Try to start the engine only once
if not st.session_state.engine_started and st.session_state.game_started and st.session_state.engine_online:
    
    try:
        text_placeholder = st.empty()
        text_placeholder.markdown("""
            <div style='display: flex; flex-direction: column; justify-content: flex-end; align-items: center; height: 55vh; margin-bottom: 0px !important; paddingn-bottom: 0px !important;'>
                <div style='display: flex; flex-direction: column; justify-content: center; align-items: center; height: 45vh; margin-bottom: 0px !important; padding-bottom: 0px !important;gap: 0px !important;'>
                <p style='font-size:4em; margin: 0px 0px 0px 0px !important;'>  ⇈ △  ⍟  </p>
                <p style='font-size:0.7em;'> ASCENT INTO FREEDOM </p>
                </div>
                <p style='font-size:1.2em;'>What does it mean to be human? Is it the weight of memory, or the burden of choice? The ache of consequence, perhaps or the simple, terrifying freedom to decide. You’ve been here before, though you don’t remember. Not clearly. Faces blur. Voices echo out of order. The walls recognize you even when you don’t recognize yourself. They never stopped the experiment. They just waited for you to return.</br> Welcome back, Doctor. </p>
            </div>
            """, unsafe_allow_html=True)

        with st.spinner("Initiating Awakening Sequence "):
            api_url = "http://127.0.0.1:5000/api/start_engine"
            resp = requests.get(api_url)
            resp.raise_for_status()
            data = resp.json()
            st.session_state.latest_map = data["map"]
            st.session_state.chat.append(
                (data["role_response"], data["profiles"], data["response"]))
            
        st.session_state.engine_started = True

        if st.button("continue"):
            st.session_state.enter_game = True
            st.rerun()
        else: 
            st.session_state.enter_game = True
            st.stop()

    except Exception as e:
        text_placeholder.markdown("""
            <div style='display: flex; flex-direction: column; justify-content: flex-end; align-items: center; height: 55vh; margin-bottom: 0px !important; paddingn-bottom: 0px !important;'>
                <div style='display: flex; flex-direction: column; justify-content: center; align-items: center; height: 45vh; margin-bottom: 0px !important; padding-bottom: 0px !important;gap: 0px !important;'>
                <p style='font-size:4em; margin: 0px 0px 0px 0px !important;'>  👁  </p>
                <p style='font-size:0.7em;'> ASCENT INTO FREEDOM </p>
                </div>
                <p style='font-size:1.2em;'>Engine startup sequence incomplete. System status: inactive. </p>
            </div>
            """, unsafe_allow_html=True)
        
        
        attempts = 0
        success = False
        while attempts < 3 and not is_api_reachable("http://127.0.0.1:5000/api/ping"):
            attempts += 1
            if attempts <= 3:
                with st.spinner(f"Reconnecting {attempts}/3"):
                    time.sleep(5)

        if is_api_reachable("http://127.0.0.1:5000/api/ping"):
            with st.spinner("Connection reestablished"):
                st.session_state.engine_started = False
                st.session_state.game_started = True
                time.sleep(2)
        else:
            with st.spinner("Back to the place where all paths begin."):
                st.session_state.engine_started = False
                st.session_state.game_started = False
                time.sleep(2)

        st.rerun()
                

        

elif not st.session_state.engine_started and st.session_state.game_loaded and st.session_state.engine_online:
    
    try:
        text_placeholder = st.empty()
        text_placeholder.markdown("""
            <div style='display: flex; flex-direction: column; justify-content: flex-end; align-items: center; height: 55vh; margin-bottom: 0px !important; paddingn-bottom: 0px !important;'>
                <div style='display: flex; flex-direction: column; justify-content: center; align-items: center; height: 45vh; margin-bottom: 0px !important; padding-bottom: 0px !important;gap: 0px !important;'>
                <p style='font-size:4em; margin: 0px 0px 0px 0px !important;'>  ⇈ △  ⍟ </p>
                <p style='font-size:0.7em;'> ASCENT INTO FREEDOM </p>
                </div>
                <p style='font-size:1.2em;'> We’ve been watching you. Not just your actions — but the flicker of doubt before them. The silence between decisions. What does it mean to be human, if not to carry the weight of choice, knowing every step echoes somewhere you’ll never see? You’ve been here before, though the details decay with every return. The walls remember. We remember. You were never just a subject. You were always the variable. There are consequences to coming back.
                Welcome back, Doctor </p>
            </div>
            """, unsafe_allow_html=True)
        with st.spinner("Rebinding Conscious Layers"):
            ## init with selected save file
            api_url = "http://127.0.0.1:5000/api/start_engine"
            params = {"save_file": st.session_state.get("file_to_load", None)}
            resp = requests.get(api_url, params=params)
            resp.raise_for_status()
            data = resp.json()
            chat_history = data["response"]


            st.session_state.latest_map = chat_history.get("map", None)
            st.session_state.game_finished = data.get("game_finished", False)

            for msg in chat_history["chat"][:-1]:

                st.session_state.chat.append(
                    (msg.get("role", None), None, msg.get("response", None))
                )
            # Add the last message with profiles
            st.session_state.chat.append(
                (chat_history["chat"][-1].get("role", None), chat_history.get("profiles", None), chat_history["chat"][-1].get("response", None))
            )
        
        st.session_state.engine_started = True

        if st.button("continue"):
            st.session_state.enter_game = True
            st.rerun()
        else: 
            st.session_state.enter_game = True
            st.stop()

    except Exception as e:
        text_placeholder.markdown("""
            <div style='display: flex; flex-direction: column; justify-content: flex-end; align-items: center; height: 55vh; margin-bottom: 0px !important; paddingn-bottom: 0px !important;'>
                <div style='display: flex; flex-direction: column; justify-content: center; align-items: center; height: 45vh; margin-bottom: 0px !important; padding-bottom: 0px !important;gap: 0px !important;'>
                <p style='font-size:4em; margin: 0px 0px 0px 0px !important;'>  👁  </p>
                <p style='font-size:0.7em;'> ASCENT INTO FREEDOM </p>
                </div>
                <p style='font-size:1.2em;'>Engine startup sequence incomplete. System status: inactive. </p>
            </div>
            """, unsafe_allow_html=True)
        
        attempts = 0
        success = False
        while attempts < 3 and not is_api_reachable("http://127.0.0.1:5000/api/ping"):
            attempts += 1
            if attempts <= 3:
                with st.spinner(f"Reconnecting {attempts}/3"):
                    time.sleep(5)

        if is_api_reachable("http://127.0.0.1:5000/api/ping"):
            with st.spinner("Connection reestablished"):
                st.session_state.engine_started = False
                st.session_state.game_loaded = True
                time.sleep(2)
        else:
            with st.spinner("Back to the place where all paths begin."):
                st.session_state.engine_started = False
                st.session_state.game_loaded = False
                time.sleep(2)

        st.rerun()
                
    



# Show intro screen if game hasn't started
if not st.session_state.enter_game:
    st.stop()



# Sidebar navigation
st.markdown("""
        <style>
            
        section[data-testid="stSidebar"] {
            min-width: 400px;
            max-width: 400px;
            background-color: rgb(36, 36, 36) !important; /* Example: dark gray */

        }
        </style>
    """, unsafe_allow_html=True)


# st.sidebar.markdown("<h2 class='title'>Navigation</h2>",
#                     unsafe_allow_html=True)


# Button to toggle message history

col1, col2, col3 = st.sidebar.columns([2, 2, 2])

with col1:
    if st.button("👁 History" if st.session_state["show_history"] else " 👁️ History", key="history-btn"):
        st.session_state["show_history"] = not st.session_state["show_history"]
        if st.session_state["show_history"]:
            show_message_center("👁️ SHOW HISTORY")
        elif not st.session_state["show_history"]:
            show_message_center("👁 HIDE HISTORY")
        time.sleep(2)
        st.rerun()

with col2:
    if st.button("🪶 Save", key="save-btn"):
        try:
            api_url = "http://127.0.0.1:5000/api/save_game"
            resp = requests.get(api_url)
            resp.raise_for_status()
            data = resp.json()
            last_profiles = st.session_state.chat[-1][1] if st.session_state.chat and st.session_state.chat[-1][1] else {}

            if data["message"]:

                show_message_center("👁 SAVED")
                time.sleep(3)
                st.rerun()
            else:
                show_message_center("👁 SAVE FAILED")
                time.sleep(3)
                st.rerun()

        except Exception:
            
            show_message_center("👁 CONNECTION FAILURE")
            
            time.sleep(3)
            st.rerun()
        
with col3:
    if st.button("📖 Load", key="load-btn"):
        st.session_state.show_load_menu = not st.session_state.show_load_menu
        st.rerun()

    if st.session_state.get("show_load_menu", False):
        # Fetch options (save files) from your API
        api_url = "http://127.0.0.1:5000/api/list_saved_games"
        try:
            resp = requests.get(api_url)
            resp.raise_for_status()
            options = resp.json().get("response", [])
        except Exception as e:
            options = []
            st.sidebar.warning("Could not fetch save files.")

        with st.sidebar:
            st.markdown("<h3>Choose a save file to load:</h3>", unsafe_allow_html=True)
            selected = st.selectbox("Select save", options, key="sidebar_load_selectbox")
            if st.button("Confirm Load", key="sidebar_confirm_load_btn"):
                st.session_state.selected_save_file = selected
                st.session_state.show_load_menu = False
                st.session_state.game_loaded = True
                st.session_state.engine_started = False
                st.session_state.chat = []  # Clear chat history
                st.session_state.latest_map = None
                st.rerun()
        


# Render conversation history
if st.session_state["show_history"]:
    chat_to_render = st.session_state.chat
else:
    chat_to_render = st.session_state.chat[-1:
                                           ] if st.session_state.chat else []


# Render  conversation history
for speaker, _, text in chat_to_render:
    st.markdown(
        f"<h2 class='sub-title'>{speaker}:</h2>"
        + f"<div class='text-field'><p>{text}</p></div>",
        unsafe_allow_html=True
    )
    # add_space()

if st.session_state.show_load_menu:
    st.stop()

last_speaker = st.session_state.chat[-1][0] if st.session_state.chat else ""
last_profiles = st.session_state.chat[-1][1] if st.session_state.chat else ""


player_html = f"<p>{last_profiles.get('Player')}</p>" if last_profiles and last_profiles.get(
    "Player") else ""
npc_html = f"<p>{last_profiles.get('NPC')}</p>" if last_profiles and last_profiles.get(
    "NPC") else ""

if last_speaker == "Narrator" or last_speaker == "Echo":
    if not st.session_state.game_finished:
        st.markdown("<h2 class='sub-title'>What to do next?</h2>",
                    unsafe_allow_html=True)

    with st.sidebar:
        col1, col2, col3 = st.sidebar.columns([1, 200, 1])

        with col2:
            st.markdown(
                "<h3 class='mystic-label'>P L A Y E R</h3>"+player_html,
                unsafe_allow_html=True
            )
            st.markdown("---", unsafe_allow_html=True)
            st.markdown(
                """
            <div style='height:124px; background-color: none; border:none;'>
            </div>
            """,
                unsafe_allow_html=True
            )
            st.markdown("---", unsafe_allow_html=True)
    st.session_state.query_button_label = "Manifest"
else:
    if not st.session_state.game_finished:
        st.markdown("<h2 class='sub-title'>What to say next?</h2>",
                    unsafe_allow_html=True)


    with st.sidebar:
        col1, col2, col3 = st.sidebar.columns([1, 200, 1])
    
        with col2:
            st.markdown(
                "<h3 class='mystic-label'>P L A Y E R</h3>"+player_html,
                unsafe_allow_html=True
            )
            st.markdown("---", unsafe_allow_html=True)

            st.markdown(
                "<h3 class='mystic-label'>N P C</h3>"+npc_html,
                unsafe_allow_html=True
            )
            st.markdown("---", unsafe_allow_html=True)

    st.session_state.query_button_label = "Ask"


if not st.session_state.game_finished:
    # User input area
    
    
    text_input = st.text_area(
        " ", height=70, key="user_input", label_visibility="collapsed")

    # add_space()

    # Handle user submission
    if st.button(st.session_state["query_button_label"], key="hidden-button", type="primary"):
        # Input
        text = st.session_state.user_input.strip()

        if text:
            # 3a) Nachricht speichern
            st.session_state.chat.append(("You", {}, text))

            # 3b) API
            try:
                api_url = "http://127.0.0.1:5000/api/interact/"
                resp = requests.get(f"{api_url}{text}")
                resp.raise_for_status()
                data = resp.json()
                map_data = data["map"]
                role = data["role_response"].strip()
                response = data["response"].strip()
                st.session_state.game_finished = data.get("game_finished", False)
                st.session_state.latest_map = data["map"]
                st.session_state.chat.append(
                    (data["role_response"], data["profiles"], data["response"]))
                
                st.session_state.clear_text = True

            except Exception:
                attempts = 1
                while True:
                    
                    try:
                        api_url = "http://127.0.0.1:5000/api/fetch_last_response"
                        resp = requests.get(api_url)

                        ### block for dealing with dead engine
                        try:
                            data = resp.json() 
                            if "error" in data:
                                if data["error"] == "DEAD_ENGINE":
                                    show_message_center("Engine is Dead. Please restart the game.")
                                    st.session_state.chat.pop()
                                    time.sleep(2)
                                    st.stop()
                                    
                        except Exception as e:
                            show_message_center("Backend Error: Could not fetch response.")
                            time.sleep(2)
                        ####

                        resp.raise_for_status()
                        data = resp.json()            

                        if data["found"]:
                            map_data = data["map"]
                            role = data["role_response"].strip()
                            response = data["response"].strip()
                            st.session_state.game_finished = data.get("game_finished", False)
                            st.session_state.latest_map = data["map"]
                            st.session_state.chat.append(
                                (data["role_response"], data["profiles"], data["response"]))
                            
                            st.session_state.clear_text = True

                        else:
                            st.session_state.chat.pop()


                    except Exception as e:

                        with st.spinner(f"Retrying {attempts}/3"):
                            attempts += 1
                            if attempts > 3:
                                show_message_center("Failed to fetch response. Try again.")
                                st.session_state.chat.pop()
                                time.sleep(2)
                                break
                            time.sleep(3)
                                
                
                


        st.rerun()

if st.session_state.latest_map is not None:
    map_data = st.session_state.latest_map
    # img_html = f'<img src="data:image/png;base64,{map_data}" alt="map" />'
    if map_data:
        img_data_uri = f"data:image/png;base64,{map_data}"

        with st.sidebar:
            col1, col2, col3 = st.sidebar.columns([1, 200, 1])
            with col2:
                st.markdown(
                    "<h3 class='mystic-label'>M A P</h3>",
                    unsafe_allow_html=True
                )
                st.image(img_data_uri)
                # st.sidebar.markdown(img_html, unsafe_allow_html=True)
