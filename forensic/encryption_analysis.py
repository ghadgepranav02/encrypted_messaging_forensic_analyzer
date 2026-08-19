from collections import Counter


def classify_messages(records):
    counts = Counter(record["Status"] for record in records)
    return {
        "total": len(records),
        "plaintext": counts.get("PLAINTEXT", 0),
        "encrypted": counts.get("ENCRYPTED", 0),
        "deleted": counts.get("DELETED", 0),
    }


def encrypted_observations(records):
    return [
        {
            "message_id": record["MessageID"],
            "status": "ENCRYPTED",
            "ciphertext": "AVAILABLE" if record.get("Ciphertext") else "NOT AVAILABLE",
            "plaintext": "NOT AVAILABLE",
            "metadata": "AVAILABLE",
            "interpretation": "Encrypted record identified. Associated metadata is available, while message content is unavailable within the analyzed evidence.",
        }
        for record in records
        if record["Status"] == "ENCRYPTED"
    ]
