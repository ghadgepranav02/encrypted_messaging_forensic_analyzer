import os

from database.connection import build_connection_url


def test_database_connection_url_targets_sql_server():
    url = build_connection_url()
    assert url.startswith("mssql+pyodbc:///")
    assert "EncryptedMessagingForensics" in url


def test_live_database_connection_when_enabled():
    if os.getenv("EMFA_RUN_SQL_TESTS") != "1":
        return
    from database.connection import verify_connection
    assert verify_connection()
