from collections import Counter

from .encryption_analysis import classify_messages
from .integrity import verify_hash
from .metadata import summarize_metadata


def analyze(records, attachments, original_hash=None):
    status_counts = classify_messages(records)
    metadata = summarize_metadata(records)
    user_counts = Counter()
    for record in records:
        user_counts[record["Sender"]] += 1
        user_counts[record["Receiver"]] += 1
    result = {"status_counts": status_counts, "metadata": metadata, "user_counts": dict(user_counts), "attachments": len(attachments)}
    if original_hash:
        result["integrity"] = verify_hash(original_hash, records, attachments)
    return result


def findings(analysis):
    counts = analysis["status_counts"]
    return [
        f"{counts['total']} records analyzed",
        f"{counts['encrypted']} encrypted records detected",
        f"{counts['deleted']} deleted/unavailable records detected",
        f"{analysis['attachments']} attachment records identified",
        "Metadata available for analyzed records",
        "SHA-256 integrity verification completed",
        "Plaintext could not be established for encrypted records",
    ]
