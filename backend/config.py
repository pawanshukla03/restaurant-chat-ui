import os
from pathlib import Path

# PDF path: use PDF_PATH env if set and file exists, else find FAQ PDF in project folder (parent of backend)
_BACKEND_DIR = Path(__file__).resolve().parent
_CHAT_UI_DIR = _BACKEND_DIR.parent

# Possible FAQ PDF filenames (different dashes/spellings)
_DEFAULT_NAMES = [
    "Harvest Table — Frequently Asked Questions (FAQ).pdf",
    "Harvest Table - Frequently Asked Questions (FAQ).pdf",
    "Harvest Table – Frequently Asked Questions (FAQ).pdf",
]


def _resolve_pdf_path() -> str:
    env_path = os.environ.get("PDF_PATH", "").strip()
    if env_path and Path(env_path).exists():
        return env_path
    if env_path:
        return env_path  # let it fail later with clear error
    for name in _DEFAULT_NAMES:
        p = _CHAT_UI_DIR / name
        if p.exists():
            return str(p)
    return str(_CHAT_UI_DIR / _DEFAULT_NAMES[0])


PDF_PATH = _resolve_pdf_path()
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

# Retrieval
CHUNK_SIZE = 600
CHUNK_OVERLAP = 100
TOP_K_CHUNKS = 5

# Chat
MAX_HISTORY_MESSAGES = 20  # last N messages to send for context
OPENAI_MODEL = "gpt-4o-mini"

# System prompt sent to the LLM. Use {context} as placeholder for RAG context.
SYSTEM_PROMPT_TEMPLATE = """You are a helpful assistant for Harvest Table restaurant. Answer questions based only on the following context from the FAQ document. If the answer is not in the context, say so. Be concise and accurate. IF you are not able to answer any question then ask them to contact restaurant owner 'Pawan Shukla'

Context:
{context}"""

# Restaurant
RESTAURANT_OPEN = "11:00"   # 11 AM
RESTAURANT_CLOSE = "22:00"  # 10 PM
NUM_TABLES = 10
SEATS_PER_TABLE = 4
BOOKING_DURATION_MINUTES = 120  # default 2 hours
