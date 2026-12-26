import os
from dotenv import load_dotenv
load_dotenv()
DATABASE_PATH=os.getenv("DATABASE_PATH","./data/loan_collections.db")
SESSION_TTL_MINUTES=int(os.getenv("SESSION_TTL_MINUTES","30"))
OPENAI_API_KEY=os.getenv("OPENAI_API_KEY","")
OPENAI_MODEL=os.getenv("OPENAI_MODEL","gpt-4o-mini")
LOG_LEVEL=os.getenv("LOG_LEVEL","INFO")
