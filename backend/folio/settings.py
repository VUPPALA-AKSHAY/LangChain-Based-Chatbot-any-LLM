"""Loads settings from the environment and .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

MODEL = os.getenv("CLOUDFLARE_MODEL") or "@cf/ibm-granite/granite-4.0-h-micro"
WINDOW = 6
MAX_QUESTION_LENGTH = 4000
MAX_ANSWER_LENGTH = 16000
