import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")
load_dotenv(PROJECT_ROOT / ".env")

APP_PASSWORD: str = os.getenv("APP_PASSWORD", "change-me-in-env")
SESSION_SECRET: str = os.getenv("SESSION_SECRET", "chan-fastapi-local-secret-change-me")
DB_PATH: Path = Path(os.getenv("DB_PATH", str(BACKEND_DIR / "data" / "chan.db")))
D1_SEED_PATH: Path = BACKEND_DIR / "data" / "d1_export.json"
FRONTEND_DIST_DIR: Path = Path(os.getenv("FRONTEND_DIST_DIR", str(PROJECT_ROOT / "frontend" / "dist")))
SECURE_COOKIE: bool = os.getenv("SECURE_COOKIE", "false").lower() in ("1", "true", "yes")
HOST: str = os.getenv("HOST", "0.0.0.0")
PORT: int = int(os.getenv("PORT", "8088"))

DEFAULT_ALERT_CONFIG = {
    "enabled": False,
    "channel": "wxpusher",
    "token": "",
    "webhook_url": "",
    "period": "m30",
    "alert_sell": True,
    "alert_highwin": True,
    "min_score": 80,
    "cooldown_min": 60,
}

DEFAULT_AI_CONFIG = {
    "provider": "deepseek",
    "api_key": "",
    "model": "deepseek-flash",
    "base_url": "",
    "enable_search": True,
}
