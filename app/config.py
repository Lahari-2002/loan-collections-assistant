
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_PATH = os.getenv(
    "DATABASE_PATH",
    "./data/loan_collections.db"
)

SESSION_TTL_MINUTES = int(
    os.getenv("SESSION_TTL_MINUTES", "30")
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Login rate limiting
LOGIN_MAX_ATTEMPTS = int(
    os.getenv("LOGIN_MAX_ATTEMPTS", "5")
)

LOGIN_LOCKOUT_MINUTES = int(
    os.getenv("LOGIN_LOCKOUT_MINUTES", "5")
)

GOOGLE_API_KEY = os.getenv(
    "GOOGLE_API_KEY",
    os.getenv("GEMINI_API_KEY", "")
)

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)