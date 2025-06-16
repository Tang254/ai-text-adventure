import streamlit as st
import requests
import base64
import os


def add_space():
    """
    Inserts a line break in the Streamlit app for spacing.
    """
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
load_css("css/style.css", "fonts/PressStart2P-Regular.ttf")

# Initialize session state variables
st.session_state.setdefault("query_button_label", "Manifest")
st.session_state.setdefault("chat", [])
st.session_state.setdefault("engine_started", False)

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
    "<p class='title'>Ascend into Freedom: Secret Laboratory</p>",
    unsafe_allow_html=True
)
add_space()

# Render  conversation history
for speaker, profiles, text in st.session_state.chat:
    npc_html = f"<p class='medieval-text'>{profiles.get('NPC')}</p>" if profiles and profiles.get(
        "NPC") else ""
    st.markdown(
        f"<p class='sub-title'>{speaker}:</p>"
        + npc_html
        + f"<p class='medieval-text'>{text}</p>",
        unsafe_allow_html=True
    )
    add_space()

# Determine prompt label based on last speaker
last_idx = -1
last_speaker = st.session_state.chat[last_idx][0] if st.session_state.chat else ""
last_profiles = st.session_state.chat[last_idx][1] if st.session_state.chat else ""
player_html = f"<p class='medieval-text'>{last_profiles.get('Player')}</p>" if profiles and profiles.get(
    "Player") else ""
if last_speaker == "Narrator":
    st.markdown("<p class='sub-title'>What to do next?</p>"
                + player_html,
                unsafe_allow_html=True)
    st.session_state.query_button_label = "Manifest"
else:
    st.markdown("<p class='sub-title'>What to say next?</p>"
                + player_html,
                unsafe_allow_html=True)
    st.session_state.query_button_label = "Ask"

# User input area
text_input = st.text_area(
    " ", height=70, key="user_input", label_visibility="hidden")
add_space()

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
            # print(data)
            role = data["role_response"].strip()
            response = data["response"].strip()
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

# Sidebar navigation
st.sidebar.markdown("<h2 class='title'>Navigation</h2>",
                    unsafe_allow_html=True)
st.sidebar.markdown(
    "<p class='medieval-text'>A place for future journeys...</p>",
    unsafe_allow_html=True
)
