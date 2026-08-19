import pandas as pd


def as_dataframe(records):
    columns = ["MessageID", "Sender", "Receiver", "MessageTimestamp", "Status", "Attachment"]
    return pd.DataFrame(records, columns=columns)


def summarize_metadata(records):
    frame = as_dataframe(records)
    if frame.empty:
        return {"records": 0, "users": 0, "with_attachments": 0}
    users = set(frame["Sender"].dropna()) | set(frame["Receiver"].dropna())
    return {
        "records": len(frame),
        "users": len(users),
        "with_attachments": int(frame["Attachment"].notna().sum()),
    }
