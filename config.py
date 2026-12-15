import os

from dotenv import load_dotenv

load_dotenv(override=True)

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini/gemini-3.5-flash")
TONES = ["Informative", "Academic", "Professional", "Accessible"]


def get_gemini_api_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()
