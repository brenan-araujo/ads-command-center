"""
Configuração central do Ads Command Center.
Suporta DEMO_MODE=true (padrão) com dados 100% fictícios para execução imediata
sem credenciais externas de Google Ads ou Meta Ads.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _get(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _get_int(name: str, default: int) -> int:
    try:
        return int(_get(name, str(default)))
    except ValueError:
        return default


def _get_bool(name: str, default: bool = False) -> bool:
    val = _get(name, str(default)).lower()
    return val in {"1", "true", "yes", "y", "on"}


class Config:
    DEMO_MODE = _get_bool("DEMO_MODE", True)

    # Google Ads (usado apenas se DEMO_MODE=false)
    GOOGLE_ADS_DEVELOPER_TOKEN = _get("GOOGLE_ADS_DEVELOPER_TOKEN")
    GOOGLE_ADS_CLIENT_ID = _get("GOOGLE_ADS_CLIENT_ID")
    GOOGLE_ADS_CLIENT_SECRET = _get("GOOGLE_ADS_CLIENT_SECRET")
    GOOGLE_ADS_REFRESH_TOKEN = _get("GOOGLE_ADS_REFRESH_TOKEN")
    GOOGLE_ADS_CUSTOMER_ID = _get("GOOGLE_ADS_CUSTOMER_ID").replace("-", "")
    GOOGLE_ADS_LOGIN_CUSTOMER_ID = _get("GOOGLE_ADS_LOGIN_CUSTOMER_ID").replace("-", "") or None

    # Meta Ads (usado apenas se DEMO_MODE=false)
    META_APP_ID = _get("META_APP_ID")
    META_AD_ACCOUNT_ID = _get("META_AD_ACCOUNT_ID")
    META_ACCESS_TOKEN = _get("META_ACCESS_TOKEN")
    META_API_VERSION = _get("META_API_VERSION", "v21.0")

    # App
    HOST = _get("APP_HOST", "127.0.0.1")
    PORT = _get_int("APP_PORT", 5000)
    DEBUG = _get_bool("APP_DEBUG", False)
    SECRET_KEY = _get("SECRET_KEY", "demo-secret-key-change-me")
    CACHE_TTL_HOURS = _get_int("CACHE_TTL_HOURS", 6)

    # Paths
    BASE_DIR = BASE_DIR
    DATA_DIR = BASE_DIR / "data"
    DB_PATH = DATA_DIR / "dashboard.db"
    SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"

    @classmethod
    def ensure_dirs(cls):
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)


Config.ensure_dirs()
