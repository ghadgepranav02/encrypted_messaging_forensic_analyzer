import hashlib
import json
from datetime import datetime, timezone


def evidence_hash(records, attachments):
    message_fields = ("MessageID", "Sender", "Receiver", "MessageTimestamp", "MessageContent", "Ciphertext", "Status")
    attachment_fields = ("FileName", "FileType", "FileSize", "SHA256Hash", "CreatedAt")
    payload = {
        "messages": [{field: record.get(field) for field in message_fields} for record in records],
        "attachments": [{field: attachment.get(field) for field in attachment_fields} for attachment in attachments],
    }
    canonical = json.dumps(payload, default=str, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def verify_hash(original_hash, records, attachments):
    current_hash = evidence_hash(records, attachments)
    return {
        "algorithm": "SHA-256",
        "original_hash": original_hash,
        "current_hash": current_hash,
        "status": "VERIFIED" if original_hash == current_hash else "INTEGRITY VIOLATION",
        "verified_at": datetime.now(timezone.utc),
    }


def simulate_tampering(records, attachments):
    modified_records = [dict(record) for record in records]
    if modified_records:
        modified_records[0]["Status"] = "DELETED" if modified_records[0]["Status"] != "DELETED" else "PLAINTEXT"
    original_hash = evidence_hash(records, attachments)
    modified_hash = evidence_hash(modified_records, attachments)
    return {
        "original_hash": original_hash,
        "modified_hash": modified_hash,
        "status": "INTEGRITY VIOLATION" if original_hash != modified_hash else "VERIFIED",
    }
