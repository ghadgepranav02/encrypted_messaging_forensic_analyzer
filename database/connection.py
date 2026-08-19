from urllib.parse import quote_plus

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from config import Config


def build_connection_url() -> str:
    parts = [
        f"DRIVER={{{Config.DB_DRIVER}}}",
        f"SERVER={Config.DB_SERVER}",
        f"DATABASE={Config.DB_DATABASE}",
        "TrustServerCertificate=yes",
    ]
    if Config.DB_TRUSTED_CONNECTION:
        parts.append("Trusted_Connection=yes")
    else:
        parts.extend([f"UID={Config.DB_USERNAME}", f"PWD={Config.DB_PASSWORD}"])
    return "mssql+pyodbc:///?odbc_connect=" + quote_plus(";".join(parts))


def get_engine() -> Engine:
    return create_engine(build_connection_url(), pool_pre_ping=True, future=True)


def verify_connection(engine: Engine | None = None) -> bool:
    active_engine = engine or get_engine()
    with active_engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True
