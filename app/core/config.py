import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional dependency path
    load_dotenv = None

if load_dotenv is not None:
    load_dotenv(BASE_DIR / ".env")


APP_TITLE = os.getenv("APP_TITLE", "Real Estate Voice Assistant")
APP_TAGLINE = os.getenv(
    "APP_TAGLINE",
    "Lead qualification + property discovery + site visit booking",
)
DB_PATH = Path(os.getenv("APP_DB_PATH", str(BASE_DIR / "real_estate_voice_assistant.db")))
CHROMA_DIR = Path(os.getenv("APP_CHROMA_PATH", str(BASE_DIR / ".chroma")))
MARKET_DATABASE_URL = os.getenv("MARKET_DATABASE_URL", "").strip()
MARKET_EVENT_BATCH_SIZE = int(os.getenv("MARKET_EVENT_BATCH_SIZE", "50"))
