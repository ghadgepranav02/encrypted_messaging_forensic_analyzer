"""Generate only fictional evidence in the configured SQL Server database."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cryptography.fernet import Fernet
from sqlalchemy import text

from database.connection import get_engine
from forensic.integrity import evidence_hash

USERS = ["Alice", "Bob", "Charlie", "David", "Eva", "Frank"]
TOPICS = [
    "Study group meets at 5 PM", "Please review the project outline", "Reminder: submit the lab notes",
    "The meeting room changed to Lab 2", "I uploaded the draft report", "Can we discuss the test plan?",
    "Bring the presentation slides", "The deadline is Friday", "Thanks for checking the calculations",
    "Let us meet after class", "The file needs one more citation", "Good luck with the demonstration",
]
ATTACHMENTS = [
    ("IMG_001.jpg", "image/jpeg", 182044), ("document_001.pdf", "application/pdf", 842110),
    ("report_001.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", 126500),
    ("notes_002.pdf", "application/pdf", 431220), ("diagram_003.png", "image/png", 257300),
    ("schedule_004.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 76420),
    ("brief_005.pdf", "application/pdf", 228900), ("slides_006.pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation", 393120),
]


def generate_records(seed=20260819, count=45):
    randomizer = random.Random(seed)
    key = Fernet.generate_key()
    cipher = Fernet(key)
    start = datetime(2026, 8, 10, 9, 0, 0)
    records = []
    for index in range(count):
        sender_index = index % len(USERS)
        receiver_index = (sender_index + randomizer.randint(1, len(USERS) - 1)) % len(USERS)
        status = "PLAINTEXT" if index % 7 in {0, 1} else ("DELETED" if index % 9 == 0 else "ENCRYPTED")
        content = randomizer.choice(TOPICS)
        records.append({
            "MessageID": f"MSG{index + 1:03d}", "Sender": USERS[sender_index], "Receiver": USERS[receiver_index],
            "MessageTimestamp": start + timedelta(hours=index // 12, minutes=index * 7, seconds=index * 13),
            "MessageContent": content if status == "PLAINTEXT" else None,
            "Ciphertext": cipher.encrypt(content.encode()).decode() if status == "ENCRYPTED" else None,
            "Status": status, "AttachmentIndex": index % len(ATTACHMENTS) if index % 6 == 0 else None,
        })
    attachments = []
    for name, file_type, file_size in ATTACHMENTS:
        attachments.append({
            "FileName": name, "FileType": file_type, "FileSize": file_size,
            "SHA256Hash": hashlib.sha256(f"synthetic:{name}:{file_size}".encode()).hexdigest(),
            "CreatedAt": start + timedelta(minutes=len(attachments) * 31),
        })
    return records, attachments


def load_into_sql_server(engine=None, seed=20260819):
    engine = engine or get_engine()
    records, attachments = generate_records(seed=seed)
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM EvidenceIntegrity"))
        connection.execute(text("DELETE FROM Messages"))
        connection.execute(text("DELETE FROM Attachments"))
        connection.execute(text("DELETE FROM EvidenceFiles"))
        connection.execute(text("DELETE FROM Users"))
        user_ids = {}
        for username in USERS:
            user_ids[username] = connection.execute(text("INSERT INTO Users (Username) OUTPUT INSERTED.UserID VALUES (:username)"), {"username": username}).scalar_one()
        attachment_ids = []
        for attachment in attachments:
            attachment_ids.append(connection.execute(text("""INSERT INTO Attachments (FileName, FileType, FileSize, SHA256Hash, CreatedAt) OUTPUT INSERTED.AttachmentID VALUES (:FileName, :FileType, :FileSize, :SHA256Hash, :CreatedAt)"""), attachment).scalar_one())
        for record in records:
            attachment_id = attachment_ids[record["AttachmentIndex"]] if record["AttachmentIndex"] is not None else None
            connection.execute(text("""INSERT INTO Messages (MessageID, SenderID, ReceiverID, MessageTimestamp, MessageContent, Ciphertext, Status, AttachmentID) VALUES (:MessageID, :SenderID, :ReceiverID, :MessageTimestamp, :MessageContent, :Ciphertext, :Status, :AttachmentID)"""), {**record, "SenderID": user_ids[record["Sender"]], "ReceiverID": user_ids[record["Receiver"]], "AttachmentID": attachment_id})
        evidence_name = "synthetic_emfa_evidence.json"
        evidence_id = connection.execute(text("""INSERT INTO EvidenceFiles (EvidenceName, EvidenceType, FilePath, AcquisitionTimestamp, Description) OUTPUT INSERTED.EvidenceID VALUES (:name, 'JSON representation', 'synthetic://emfa/evidence', SYSUTCDATETIME(), :description)"""), {"name": evidence_name, "description": "Synthetic records generated for controlled forensic simulation."}).scalar_one()
        original_hash = evidence_hash(records, attachments)
        connection.execute(text("""INSERT INTO EvidenceIntegrity (EvidenceID, OriginalHash, CurrentHash, VerificationStatus, VerifiedAt) VALUES (:evidence_id, :original_hash, :current_hash, 'VERIFIED', SYSUTCDATETIME())"""), {"evidence_id": evidence_id, "original_hash": original_hash, "current_hash": original_hash})
    return {"messages": len(records), "encrypted": sum(r["Status"] == "ENCRYPTED" for r in records), "plaintext": sum(r["Status"] == "PLAINTEXT" for r in records), "deleted": sum(r["Status"] == "DELETED" for r in records), "attachments": len(attachments)}


if __name__ == "__main__":
    print(json.dumps(load_into_sql_server(), indent=2))
