import os
from dotenv import load_dotenv

load_dotenv()

UPSTAGE_API_KEY = os.getenv("UPSTAGE_API_KEY", "")
UPSTAGE_BASE_URL = "https://api.upstage.ai/v1/solar"
UPSTAGE_IE_BASE_URL = "https://api.upstage.ai/v1/information-extraction"
UPSTAGE_DOCAI_BASE_URL = "https://api.upstage.ai/v1/document-ai"
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./solarstage.db")
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
