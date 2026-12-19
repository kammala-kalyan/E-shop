import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "")
FRONTEND_URLS = [u.strip() for u in os.getenv("FRONTEND_URLS", "http://localhost:3000").split(",")]
DATA_DIR = Path(os.getenv("DATA_DIR", BACKEND_DIR / "data"))


def _models(name: str, default: str) -> list[str]:
    return [m.strip() for m in os.getenv(name, default).split(",") if m.strip()]


# The judge uses different models from the writers so they don't share blind spots.
# The first one was chosen by eval/run_judge.py: accurate, and much faster than 3.8.
WRITER_MODELS = _models("WRITER_MODELS", "gemini-3.5-flash-lite")
JUDGE_MODELS = _models("JUDGE_MODELS", "gemini-3.1-flash-lite,gemini-3.8-flash")

LLM_TIMEOUT_SECONDS = 30  # then try the next model

MAX_REWRITES = 4  # per section, then the product goes to human review
