"""All app settings in one place.

Values are read from environment variables (loaded from .env on your computer)
or from Streamlit secrets (on Streamlit Community Cloud).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def get_setting(name: str, default: str = "") -> str:
    """Return a setting from the environment, then Streamlit secrets."""
    value = os.getenv(name)
    if value:
        return value.strip()
    try:
        import streamlit as st

        return str(st.secrets.get(name, default)).strip()
    except Exception:  # no secrets.toml file, or Streamlit not running
        return default


def get_int(name: str, default: int) -> int:
    """Return a whole-number setting. Fall back to the default if invalid."""
    try:
        return int(get_setting(name, str(default)))
    except ValueError:
        return default


APP_NAME = "My AI"

# --- Assistant --------------------------------------------------------------
# Seconds between words, so replies appear to be typed.
TYPING_DELAY = 0.02

# --- Storage ----------------------------------------------------------------
DATABASE_PATH = get_setting("DATABASE_PATH", str(BASE_DIR / "data" / "my_ai.db"))

# --- Limits -----------------------------------------------------------------
MAX_MESSAGE_CHARS = 8000
MAX_FILE_MB = 5
ALLOWED_FILE_TYPES = [
    "png", "jpg", "jpeg", "webp", "pdf",
    "txt", "md", "py", "js", "html", "css", "csv", "json",
]

# --- Sessions and sign-up ---------------------------------------------------
SESSION_TIMEOUT_MINUTES = get_int("SESSION_TIMEOUT_MINUTES", 60)
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15
# If set, people need this code to create an account.
SIGNUP_CODE = get_setting("SIGNUP_CODE")
