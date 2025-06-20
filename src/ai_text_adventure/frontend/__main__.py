import streamlit as st
import requests
import base64
from io import BytesIO
import os
from PIL import Image

st.set_page_config(layout="wide")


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


# Load styling
load_css("css/style.css", "fonts/Cardo-Bold.ttf")

# Initialize session state variables
st.session_state.setdefault("query_button_label", "Manifest")
st.session_state.setdefault("chat", [])
st.session_state.setdefault("engine_started", False)
st.session_state.setdefault("show_history", False)
st.session_state.setdefault("latest_map", None)

if st.session_state.get("clear_text", False):
    st.session_state.user_input = ""
    st.session_state.clear_text = False

# On first run, start the engine and store its initial response\
if not st.session_state.engine_started:
    try:
        api_url = "http://127.0.0.1:5000/api/start_engine"
        resp = requests.get(api_url)
        resp.raise_for_status()
        data = resp.json()
        map_data = data["map"]
        st.session_state.latest_map = data["map"]
        st.session_state.chat.append(
            (data["role_response"], data["profiles"], data["response"]))
    except Exception:
        st.session_state.chat.append((
            "Narrator",
            {},
            "The engine refused to awaken 🕯️🪞. <i>'The path forward is shrouded in darkness.'</i>"
        ))
    st.session_state.engine_started = True

# Main title
st.markdown(
    "<h1 class='title'>Ascend into Freedom: Secret Laboratory</p>",
    unsafe_allow_html=True
)
# add_space()


# Sidebar navigation
st.markdown(f'''
    <style>
        section[data-testid="stSidebar"] .css-ng1t4o {{width: 14rem;}}
        section[data-testid="stSidebar"] .css-1d391kg {{width: 14rem;}}
    </style>
''', unsafe_allow_html=True)


# st.sidebar.markdown("<h2 class='title'>Navigation</h2>",
#                     unsafe_allow_html=True)


# Button to toggle message history

col1, col2, col3 = st.sidebar.columns([2, 2, 2])

with col1:
    if st.button("👁 History" if st.session_state["show_history"] else " 👁️ History", key="history-btn"):
        st.session_state["show_history"] = not st.session_state["show_history"]
        st.rerun()

with col2:
    if st.button("🪶 Save", key="save-btn"):
        # TODO: Implement your save game logic here
        st.session_state.chat.append(
            ("System", {}, "Game saved.")
        )
        st.rerun()
with col3:
    if st.button("📖 Load", key="load-btn"):
        st.session_state.chat.append(
            ("System", {}, "Game loaded!")
        )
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

last_speaker = st.session_state.chat[-1][0] if st.session_state.chat else ""
last_profiles = st.session_state.chat[-1][1] if st.session_state.chat else ""


player_html = f"<h3>{last_profiles.get('Player')}</h3>" if last_profiles and last_profiles.get(
    "Player") else ""
npc_html = f"<h3>{last_profiles.get('NPC')}</h3>" if last_profiles and last_profiles.get(
    "NPC") else ""


if last_speaker == "Narrator":
    st.markdown("<h2 class='sub-title'>What to do next?</h2>",
                unsafe_allow_html=True)

    st.sidebar.markdown(
        "<h3 class='mystic-label'>P L A Y E R</h3>"+player_html,
        unsafe_allow_html=True
    )
    add_space(True)

    st.sidebar.markdown(
        """
    <div style='height:200px; background-color: none; border:none;'>
    </div>
    """,
        unsafe_allow_html=True
    )
    st.session_state.query_button_label = "Manifest"
else:
    st.markdown("<h2 class='sub-title'>What to say next?</h2>",
                unsafe_allow_html=True)

    inner_html = "<h3 class='mystic-label'>P L A Y E R</h3>"+player_html
    st.sidebar.markdown(
        """
    <div style='height:200px; background-color: none; border:none;'>
    {inner_html}
    </div>
    """.format(inner_html=inner_html),
        unsafe_allow_html=True
    )

    add_space(True)

    st.sidebar.markdown(
        "<h3 class='mystic-label'>N P C</h3>"+npc_html,
        unsafe_allow_html=True
    )
    st.session_state.query_button_label = "Ask"


# User input area
text_input = st.text_area(
    " ", height=70, key="user_input", label_visibility="collapsed")
# add_space()

# Handle user submission
if st.button(st.session_state["query_button_label"], key="hidden-button", type="primary"):
    # Input
    text = st.session_state.user_input.strip()

    st.session_state.clear_text = True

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

            st.session_state.latest_map = data["map"]
            st.session_state.chat.append(
                (data["role_response"], data["profiles"], data["response"]))
        except Exception:
            st.session_state.chat.append(
                ("Narrator", {}, "The engine remained silent 🕯️🪞."))

    else:
        # 3c) Leere Eingabe
        st.session_state.chat.append(
            ("Narrator", {}, "The void offers no answers..."))

    st.rerun()

if st.session_state.latest_map is not None:
    map_data = st.session_state.latest_map
    # img_html = f'<img src="data:image/png;base64,{map_data}" alt="map" />'
    img_data_uri = f"data:image/png;base64,{map_data}"
    add_space(True)
    add_space(True)

    st.sidebar.markdown(
        "<h3 class='mystic-label'>M A P</h3>",
        unsafe_allow_html=True
    )
    st.sidebar.image(img_data_uri)
    # st.sidebar.markdown(img_html, unsafe_allow_html=True)
