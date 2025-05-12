import streamlit_js_eval
import streamlit.components.v1 as components
import streamlit as st
import requests
import base64
import os

# Function to encode text to base64 (for pseudo-saving state in URL)


def add_space():
    st.markdown("<br>", unsafe_allow_html=True)


def render_response(response):
    response_data = response.json()
    text_response = response_data["response"]
    role_response = response_data["role_response"]
    # Display the API response above the input field
    role.markdown(
        f"<p class='sub-title'>{role_response+":"}</p>",
        unsafe_allow_html=True,
    )
    response_placeholder.markdown(
        f"<p class='medieval-text'>{text_response}</p>",
        unsafe_allow_html=True,
    )

    # Dynamically set the label based on the role_response
    if role_response == "Narrator":
        input_label.markdown(
            f"<p class='sub-title'>What to do next?</p>",
            unsafe_allow_html=True,
        )
        st.session_state["query_button_label"] = "Manisfest"
    else:
        input_label.markdown(
            f"<p class='sub-title'>What to say next?</p>",
            unsafe_allow_html=True,
        )
        st.session_state["query_button_label"] = "Ask"


def encode_text(text):
    return base64.urlsafe_b64encode(text.encode()).decode()


# --- Load the custom font ---
def load_css(css_file_path, font_file_path):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Construct absolute paths for the CSS and font files
    css_file_path = os.path.join(current_dir, css_file_path)
    font_file_path = os.path.join(current_dir, font_file_path)

    with open(font_file_path, "rb") as font_file:
        font_data = font_file.read()
    font_base64 = base64.b64encode(font_data).decode()

    with open(css_file_path, "r") as css_file:
        css = css_file.read().replace("{font_base64}", font_base64)
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    # Add CSS to hide the "Hidden Button"
    hide_button_css = """
        <style>
        button[aria-label="Hidden Button"] {
            display: none;
        }
        </style>
    """
    st.markdown(hide_button_css, unsafe_allow_html=True)


# Load the CSS and font
load_css("css/style.css", "fonts/PressStart2P-Regular.ttf")
st.session_state["query_button_label"] = "Manisfest"
# --- App Content ---
st.markdown("<p class='title'>Ascend into Freedom: Fragile Chains</p>",
            unsafe_allow_html=True)
add_space()
# Placeholder for the API response
role = st.empty()  # Could be narrator or an npc
add_space()
response_placeholder = st.empty()
add_space()

# Input field for the user to write their tale
input_label = st.empty()
text_input = st.text_area(" ", height=70, label_visibility="hidden")
add_space()


# initialize Game engine
try:
    # Replace with your actual API URL
    api_url = "http://127.0.0.1:5000/api/start_engine"
    response = requests.get(f"{api_url}")
    if response.status_code == 200:
        render_response(response)
    else:
        response_placeholder.markdown(
            f"<p class='medieval-text'>Error: {response.status_code} - {response.reason}</p>",
            unsafe_allow_html=True,
        )
except Exception as e:
    response_placeholder.markdown(
        f"<p class='medieval-text'>The engine refused to awaken 🕯️🪞. <i>'The path forward is shrouded in darkness.'</i></p>",
        unsafe_allow_html=True,
    )

if st.button(st.session_state["query_button_label"], key="hidden-button", type="primary"):
    input_prompt = text_input.strip()
    if input_prompt:
        # Send the input to the API
        try:
            # Replace with your actual API URL
            api_url = "http://127.0.0.1:5000/api/interact/"
            response = requests.get(f"{api_url}{input_prompt}")
            if response.status_code == 200:
                render_response(response)
            else:
                response_placeholder.markdown(
                    f"<p class='medieval-text'>The engine answered 🕯️🪞. <i>'{response.status_code} is...'</i></p>",
                    unsafe_allow_html=True,
                )
        except Exception as e:
            response_placeholder.markdown(
                f"<p class='medieval-text'>The engine remained silent 🕯️🪞. <i>'Reality resists your will.'</i></p>",
                unsafe_allow_html=True,
            )
    else:
        response_placeholder.markdown(
            f"<p class='medieval-text'>The engine faltered 🕯️🪞. <i>'The void offers no answers...'</i></p>",
            unsafe_allow_html=True,
        )

# Sidebar content
st.sidebar.markdown("<h2 class='title'>Navigation</h2>",
                    unsafe_allow_html=True)
st.sidebar.markdown(
    "<p class='medieval-text'>A place for future journeys...</p>", unsafe_allow_html=True)
