from collections import Counter


def summarize_imported_messages(records):
    senders = Counter(row["Sender"] for row in records if row.get("Sender"))
    receivers = Counter(row["Receiver"] for row in records if row.get("Receiver"))
    timestamps = [row["MessageTimestamp"] for row in records if row.get("MessageTimestamp")]
    return {
        "total": len(records),
        "senders": len(senders),
        "receivers": len(receivers),
        "most_active_sender": senders.most_common(1)[0][0] if senders else None,
        "most_active_receiver": receivers.most_common(1)[0][0] if receivers else None,
        "first_timestamp": min(timestamps) if timestamps else None,
        "last_timestamp": max(timestamps) if timestamps else None,
        "encrypted": sum(str(row.get("Status", "")).upper() == "ENCRYPTED" for row in records),
        "unavailable": sum(str(row.get("Status", "")).upper() in {"DELETED", "UNAVAILABLE"} or not row.get("MessageContent") for row in records),
    }