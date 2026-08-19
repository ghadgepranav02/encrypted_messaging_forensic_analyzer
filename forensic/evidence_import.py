"""Safe local evidence import and lightweight parsing helpers."""
import csv
import hashlib
import json
import mimetypes
import re
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {".csv", ".json", ".txt", ".log", ".zip"}
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
FIELD_ALIASES = {
    "sender": {"sender", "from", "author", "user"},
    "receiver": {"receiver", "to", "recipient"},
    "timestamp": {"timestamp", "datetime", "date_time", "date", "time", "created_at"},
    "content": {"message", "content", "text", "body", "message_content"},
    "status": {"status", "state", "availability"},
    "attachment": {"filename", "file_name", "attachment", "attachment_name"},
}


def validate_upload(filename, size):
    safe_name = secure_filename(filename or "")
    suffix = Path(safe_name).suffix.lower()
    if not safe_name or suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported evidence type. Allowed: CSV, JSON, TXT, LOG, ZIP.")
    if size <= 0:
        raise ValueError("Empty evidence files are not accepted.")
    if size > MAX_UPLOAD_BYTES:
        raise ValueError("Evidence file exceeds the 50 MB upload limit.")
    return safe_name, suffix


def sha256_file(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()
    with path.open("rb") as evidence_file:
        for chunk in iter(lambda: evidence_file.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def evidence_paths(root, case_id):
    case_root = Path(root) / secure_filename(case_id)
    return {name: case_root / name for name in ("original", "working", "reports", "hashes")}


def preserve_upload(file_storage, root, case_id):
    safe_name = secure_filename(file_storage.filename or "")
    suffix = Path(safe_name).suffix.lower()
    if not safe_name or suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported evidence type. Allowed: CSV, JSON, TXT, LOG, ZIP.")
    data = file_storage.read(MAX_UPLOAD_BYTES + 1)
    validate_upload(safe_name, len(data))
    paths = evidence_paths(root, case_id)
    paths["original"].mkdir(parents=True, exist_ok=True)
    paths["working"].mkdir(parents=True, exist_ok=True)
    paths["reports"].mkdir(parents=True, exist_ok=True)
    paths["hashes"].mkdir(parents=True, exist_ok=True)
    target = paths["original"] / safe_name
    if target.exists():
        stem, extension = target.stem, target.suffix
        target = paths["original"] / f"{stem}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}{extension}"
    target.write_bytes(data)
    working = paths["working"] / target.name
    shutil.copy2(target, working)
    return {"path": target, "working_path": working, "name": target.name, "suffix": suffix, "size": len(data), "hash": sha256_file(target), "mime": mimetypes.guess_type(target.name)[0] or "application/octet-stream"}


def detect_mapping(fieldnames):
    normalized = {str(name).strip().lower().replace(" ", "_"): name for name in fieldnames}
    return {target: next((normalized[name] for name in aliases if name in normalized), None) for target, aliases in FIELD_ALIASES.items()}


def parse_timestamp(value):
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d-%m-%Y %H:%M:%S", "%m/%d/%Y %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def normalize_status(value):
    status = str(value or "PLAINTEXT").strip().upper()
    if status in {"DELIVERED", "SENT", "READ", "AVAILABLE", "PLAINTEXT"}:
        return "PLAINTEXT"
    if status in {"ENCRYPTED", "CIPHERtext".upper()}:
        return "ENCRYPTED"
    if status in {"DELETED", "REMOVED", "UNAVAILABLE"}:
        return "DELETED"
    return status


def normalize_content(content, status):
    return None if status in {"ENCRYPTED", "DELETED"} else content


def parse_messages(path):
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="", errors="replace") as source:
            reader = csv.DictReader(source)
            mapping = detect_mapping(reader.fieldnames or [])
            rows = []
            for row in reader:
                raw_status = row.get(mapping["status"]) if mapping["status"] else "PLAINTEXT"
                attachment = row.get(mapping["attachment"]) if mapping["attachment"] else None
                status = normalize_status(raw_status)
                if status not in {"PLAINTEXT", "ENCRYPTED", "DELETED"} and normalize_status(attachment) == "PLAINTEXT":
                    content = f"{row.get(mapping['content']) or ''}{raw_status or ''}".strip()
                    status, attachment = "PLAINTEXT", None
                else:
                    content = row.get(mapping["content"]) if mapping["content"] else None
                rows.append({"sender": row.get(mapping["sender"]) if mapping["sender"] else None, "receiver": row.get(mapping["receiver"]) if mapping["receiver"] else None, "timestamp": parse_timestamp(row.get(mapping["timestamp"])) if mapping["timestamp"] else None, "content": normalize_content(content, status), "status": status, "attachment": attachment})
            return rows, mapping, None
    if suffix == ".json":
        try:
            payload = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError as error:
            return [], {}, f"Invalid JSON: {error}"
        values = payload if isinstance(payload, list) else payload.get("messages", payload.get("events", [])) if isinstance(payload, dict) else []
        if not isinstance(values, list):
            return [], {}, "JSON parsed, but no list of messages or events was found."
        mapping = detect_mapping(values[0].keys() if values and isinstance(values[0], dict) else [])
        rows = []
        for item in values:
            if not isinstance(item, dict):
                continue
            status = normalize_status(item.get(mapping["status"]) if mapping["status"] else "PLAINTEXT")
            rows.append({"sender": item.get(mapping["sender"]) if mapping["sender"] else None, "receiver": item.get(mapping["receiver"]) if mapping["receiver"] else None, "timestamp": parse_timestamp(item.get(mapping["timestamp"])) if mapping["timestamp"] else None, "content": normalize_content(item.get(mapping["content"]) if mapping["content"] else None, status), "status": status, "attachment": item.get(mapping["attachment"]) if mapping["attachment"] else None})
        return rows, mapping, None
    if suffix in {".txt", ".log"}:
        rows = []
        pattern = re.compile(r"^(?P<timestamp>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})\s+(?P<content>.*)$")
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            match = pattern.match(line.strip())
            rows.append({"sender": None, "receiver": None, "timestamp": parse_timestamp(match.group("timestamp")) if match else None, "content": match.group("content") if match else line, "status": "PLAINTEXT", "attachment": None})
        return rows, {"confidence": "Medium"}, None
    if suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            unsafe = [item for item in archive.namelist() if Path(item).is_absolute() or ".." in Path(item).parts]
            if unsafe:
                return [], {}, "ZIP contains unsafe path entries and was not extracted."
        return [], {}, "ZIP preserved safely; inspect member files individually before parsing."
    return [], {}, "No parser is available for this extension."
