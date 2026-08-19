def build_timeline(records, attachments=None):
    events = [
        {
            "timestamp": record["MessageTimestamp"],
            "kind": "MESSAGE",
            "title": f"{record['Sender']} -> {record['Receiver']}",
            "description": f"{record['Status'].title()} record",
            "status": record["Status"],
            "message_id": record["MessageID"],
        }
        for record in records
    ]
    for attachment in attachments or []:
        events.append({
            "timestamp": attachment["CreatedAt"],
            "kind": "ATTACHMENT",
            "title": "Attachment uploaded",
            "description": attachment["FileName"],
            "status": "ATTACHMENT",
            "message_id": attachment.get("AssociatedMessage"),
        })
    return sorted(events, key=lambda event: event["timestamp"])
