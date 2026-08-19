from datetime import datetime

from sqlalchemy import text


def fetch_dashboard(engine):
    sql = text("""
        SELECT
            (SELECT COUNT(*) FROM Messages) AS total_messages,
            (SELECT COUNT(*) FROM Messages WHERE Status = 'ENCRYPTED') AS encrypted_messages,
            (SELECT COUNT(*) FROM Messages WHERE Status = 'PLAINTEXT') AS plaintext_messages,
            (SELECT COUNT(*) FROM Messages WHERE Status = 'DELETED') AS deleted_messages,
            (SELECT COUNT(*) FROM Attachments) AS attachments,
            (SELECT COUNT(*) FROM Users) AS users
    """)
    with engine.connect() as connection:
        return dict(connection.execute(sql).mappings().one())


def fetch_metadata(engine, search="", status="ALL"):
    sql = text("""
        SELECT m.MessageID, s.Username AS Sender, r.Username AS Receiver,
               m.MessageTimestamp, m.Status, a.FileName AS Attachment
        FROM Messages m
        JOIN Users s ON s.UserID = m.SenderID
        JOIN Users r ON r.UserID = m.ReceiverID
        LEFT JOIN Attachments a ON a.AttachmentID = m.AttachmentID
        WHERE (:status = 'ALL' OR m.Status = :status)
          AND (:search = '' OR m.MessageID LIKE :like_search OR s.Username LIKE :like_search
               OR r.Username LIKE :like_search OR m.Status LIKE :like_search
               OR COALESCE(a.FileName, '') LIKE :like_search)
        ORDER BY m.MessageTimestamp
    """)
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(sql, {"status": status, "search": search, "like_search": f"%{search}%"}).mappings()]


def fetch_messages(engine):
    sql = text("""
        SELECT m.MessageID, s.Username AS Sender, r.Username AS Receiver,
               m.MessageTimestamp, m.MessageContent, m.Ciphertext, m.Status
        FROM Messages m
        JOIN Users s ON s.UserID = m.SenderID
        JOIN Users r ON r.UserID = m.ReceiverID
        ORDER BY m.MessageTimestamp
    """)
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(sql).mappings()]


def fetch_timeline(engine, user="ALL", status="ALL", date_value=""):
    sql = text("""
        SELECT m.MessageID, m.MessageTimestamp, s.Username AS Sender, r.Username AS Receiver,
               m.Status, a.FileName AS Attachment
        FROM Messages m
        JOIN Users s ON s.UserID = m.SenderID
        JOIN Users r ON r.UserID = m.ReceiverID
        LEFT JOIN Attachments a ON a.AttachmentID = m.AttachmentID
        WHERE (:user = 'ALL' OR s.Username = :user OR r.Username = :user)
          AND (:status = 'ALL' OR m.Status = :status)
          AND (:date_value = '' OR CONVERT(date, m.MessageTimestamp) = :date_value)
        ORDER BY m.MessageTimestamp
    """)
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(sql, {"user": user, "status": status, "date_value": date_value}).mappings()]


def fetch_attachments(engine):
    sql = text("""
        SELECT a.FileName, a.FileType, a.FileSize, a.SHA256Hash, a.CreatedAt,
               STRING_AGG(m.MessageID, ', ') AS AssociatedMessage
        FROM Attachments a LEFT JOIN Messages m ON m.AttachmentID = a.AttachmentID
        GROUP BY a.AttachmentID, a.FileName, a.FileType, a.FileSize, a.SHA256Hash, a.CreatedAt
        ORDER BY a.CreatedAt
    """)
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(sql).mappings()]


def fetch_integrity(engine):
    sql = text("""
        SELECT ef.EvidenceName, ei.HashAlgorithm, ei.OriginalHash, ei.CurrentHash,
               ei.VerificationStatus, ei.VerifiedAt
        FROM EvidenceIntegrity ei JOIN EvidenceFiles ef ON ef.EvidenceID = ei.EvidenceID
        ORDER BY ei.VerifiedAt DESC
    """)
    with engine.connect() as connection:
        row = connection.execute(sql).mappings().first()
        return dict(row) if row else None
