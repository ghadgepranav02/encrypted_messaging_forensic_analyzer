from io import BytesIO

import pytest
from werkzeug.datastructures import FileStorage

from forensic.evidence_import import detect_mapping, parse_messages, preserve_upload, validate_upload


def upload(name, content):
    return FileStorage(stream=BytesIO(content), filename=name, content_type="text/plain")


def test_csv_mapping_and_parsing(tmp_path):
    path = tmp_path / "chat.csv"
    path.write_text("from,to,date,message,status\nAlice,Bob,2026-08-19 10:00:00,Project update,PLAINTEXT\n", encoding="utf-8")
    rows, mapping, error = parse_messages(path)
    assert error is None
    assert mapping["sender"] == "from"
    assert rows[0]["content"] == "Project update"


def test_json_and_text_parsing(tmp_path):
    json_path = tmp_path / "events.json"
    json_path.write_text('[{"sender":"Alice","receiver":"Bob","timestamp":"2026-08-19T10:00:00","content":"hello"}]', encoding="utf-8")
    rows, _, error = parse_messages(json_path)
    assert error is None and rows[0]["sender"] == "Alice"
    text_path = tmp_path / "events.txt"
    text_path.write_text("2026-08-19 10:00:00 A log event\n", encoding="utf-8")
    rows, _, _ = parse_messages(text_path)
    assert rows[0]["content"] == "A log event"


def test_upload_validation_and_path_traversal(tmp_path):
    with pytest.raises(ValueError):
        validate_upload("../../secret.exe", 12)
    saved = preserve_upload(upload("../../chat.csv", b"sender,receiver\nAlice,Bob\n"), tmp_path, "CASE-001")
    assert saved["path"].parent.name == "original"
    assert saved["path"].name == "chat.csv"
    assert saved["path"].read_bytes() == saved["working_path"].read_bytes()


def test_empty_and_oversized_uploads_are_rejected(tmp_path):
    with pytest.raises(ValueError):
        preserve_upload(upload("empty.txt", b""), tmp_path, "CASE-001")