from datetime import datetime

from forensic.timeline import build_timeline


def test_timeline_ordering():
    records = [
        {"MessageID": "MSG2", "MessageTimestamp": datetime(2026, 8, 10, 10), "Sender": "Bob", "Receiver": "Alice", "Status": "ENCRYPTED"},
        {"MessageID": "MSG1", "MessageTimestamp": datetime(2026, 8, 10, 9), "Sender": "Alice", "Receiver": "Bob", "Status": "PLAINTEXT"},
    ]
    events = build_timeline(records)
    assert [event["message_id"] for event in events] == ["MSG1", "MSG2"]
