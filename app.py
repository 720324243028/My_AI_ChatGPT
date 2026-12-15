"""Entry point. Run with:  streamlit run app.py"""

import streamlit as st

import config
import database
from components import session
from components.chat_interface import render_chat
from components.sidebar import render_sidebar

st.set_page_config(page_title=config.APP_NAME, page_icon="✨", layout="centered")


@st.cache_resource
def setup_database() -> bool:
    """Create the tables once when the server starts."""
    database.init_db()
    return True


setup_database()

chat_page = st.Page(render_chat, title="Chat", url_path="chat", default=True)
login_page = st.Page("pages/login.py", title="Log in", url_path="login")
signup_page = st.Page("pages/signup.py", title="Sign up", url_path="signup")
settings_page = st.Page("pages/settings.py", title="Settings", url_path="settings")

page = st.navigation(
    [chat_page, login_page, signup_page, settings_page], position="hidden"
)

user = session.current_user()
public_page = page.title in (login_page.title, signup_page.title)

# Guard: visitors only see login/sign-up, logged-in users only see the app.
if user is None and not public_page:
    st.switch_page(login_page)
if user is not None and public_page:
    st.switch_page(chat_page)

session.apply_style(user)
if user is not None:
    render_sidebar(user, chat_page, settings_page)
page.run()
