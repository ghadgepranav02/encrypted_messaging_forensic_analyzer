import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "emfa-local-development-key")
    DB_SERVER = os.getenv("DB_SERVER", "localhost")
    DB_DATABASE = os.getenv("DB_DATABASE", "EncryptedMessagingForensics")
    DB_DRIVER = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    DB_TRUSTED_CONNECTION = _as_bool(os.getenv("DB_TRUSTED_CONNECTION"), True)
    DB_USERNAME = os.getenv("DB_USERNAME", "")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    EVIDENCE_ROOT = Path(os.getenv("EVIDENCE_ROOT", BASE_DIR / "evidence"))
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024
    INVESTIGATOR_NAME = os.getenv("INVESTIGATOR_NAME", "Local Investigator")
