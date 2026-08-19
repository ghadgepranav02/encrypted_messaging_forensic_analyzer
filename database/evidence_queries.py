from sqlalchemy import text


def create_case(engine, case_id, case_name, description, investigator, investigation_date, evidence_description):
    with engine.begin() as connection:
        connection.execute(text("""INSERT INTO Cases (CaseID, CaseName, Description, InvestigatorName, InvestigationDate, EvidenceDescription) VALUES (:case_id, :case_name, :description, :investigator, :investigation_date, :evidence_description)"""), locals())


def list_cases(engine):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text("SELECT CaseID, CaseName, Description, InvestigatorName, InvestigationDate, CreatedAt FROM Cases ORDER BY CreatedAt DESC")).mappings()]


def get_case(engine, case_id):
    with engine.connect() as connection:
        row = connection.execute(text("SELECT * FROM Cases WHERE CaseID = :case_id"), {"case_id": case_id}).mappings().first()
        return dict(row) if row else None


def insert_evidence_item(engine, item):
    with engine.begin() as connection:
        return connection.execute(text("""INSERT INTO EvidenceItems (CaseID, OriginalName, StoredOriginalPath, WorkingPath, Extension, MimeType, FileSize, CreatedAt, ModifiedAt, ImportedAt, OriginalHash, IntegrityStatus, ParseStatus) OUTPUT INSERTED.EvidenceItemID VALUES (:case_id, :name, :original_path, :working_path, :extension, :mime, :size, :created_at, :modified_at, SYSUTCDATETIME(), :hash, 'VERIFIED', :parse_status)"""), item).scalar_one()


def insert_hash(engine, evidence_id, original_hash, current_hash, status):
    with engine.begin() as connection:
        connection.execute(text("""INSERT INTO EvidenceHashes (EvidenceItemID, OriginalHash, CurrentHash, VerificationStatus, VerifiedAt) VALUES (:evidence_id, :original_hash, :current_hash, :status, SYSUTCDATETIME())"""), locals())


def list_evidence(engine, case_id="", mime="", hash_value=""):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text("""SELECT e.*, c.CaseName FROM EvidenceItems e JOIN Cases c ON c.CaseID = e.CaseID WHERE (:case_id = '' OR e.CaseID = :case_id) AND (:mime = '' OR e.MimeType LIKE :mime_like) AND (:hash_value = '' OR e.OriginalHash = :hash_value) ORDER BY e.ImportedAt DESC"""), {"case_id": case_id, "mime": mime, "mime_like": f"%{mime}%", "hash_value": hash_value}).mappings()]


def get_evidence(engine, evidence_id):
    with engine.connect() as connection:
        row = connection.execute(text("SELECT * FROM EvidenceItems WHERE EvidenceItemID = :evidence_id"), {"evidence_id": evidence_id}).mappings().first()
        return dict(row) if row else None


def update_integrity(engine, evidence_id, current_hash, status):
    with engine.begin() as connection:
        connection.execute(text("UPDATE EvidenceItems SET IntegrityStatus = :status WHERE EvidenceItemID = :evidence_id"), locals())


def insert_messages(engine, case_id, evidence_id, rows):
    with engine.begin() as connection:
        for index, row in enumerate(rows, 1):
            connection.execute(text("""INSERT INTO ImportedMessages (CaseID, EvidenceItemID, SourceRow, Sender, Receiver, MessageTimestamp, MessageContent, Status, AttachmentName) VALUES (:case_id, :evidence_id, :source_row, :sender, :receiver, :timestamp, :content, :status, :attachment)"""), {"case_id": case_id, "evidence_id": evidence_id, "source_row": index, **row})


def list_imported_messages(engine, case_id):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text("SELECT * FROM ImportedMessages WHERE CaseID = :case_id ORDER BY MessageTimestamp, ImportedMessageID"), {"case_id": case_id}).mappings()]


def audit(engine, action, case_id=None, evidence_id=None, investigator="", result="", details=""):
    with engine.begin() as connection:
        connection.execute(text("""INSERT INTO AuditLogs (Action, CaseID, EvidenceItemID, InvestigatorName, Result, Details) VALUES (:action, :case_id, :evidence_id, :investigator, :result, :details)"""), locals())


def list_audit(engine, case_id=""):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text("SELECT * FROM AuditLogs WHERE (:case_id = '' OR CaseID = :case_id) ORDER BY CreatedAt DESC"), {"case_id": case_id}).mappings()]


def search_messages(engine, case_id, query):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text("""SELECT * FROM ImportedMessages WHERE CaseID = :case_id AND MessageContent IS NOT NULL AND MessageContent LIKE :query ORDER BY MessageTimestamp"""), {"case_id": case_id, "query": f"%{query}%"}).mappings()]


def communication_pairs(engine, case_id):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text("""SELECT Sender AS sender, Receiver AS receiver, COUNT(*) AS count FROM ImportedMessages WHERE CaseID = :case_id AND Sender IS NOT NULL AND Receiver IS NOT NULL GROUP BY Sender, Receiver ORDER BY COUNT(*) DESC"""), {"case_id": case_id}).mappings()]


def imported_timeline(engine, case_id):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text("""SELECT ImportedMessageID AS MessageID, MessageTimestamp, Sender, Receiver, Status, AttachmentName AS Attachment FROM ImportedMessages WHERE CaseID = :case_id ORDER BY MessageTimestamp, ImportedMessageID"""), {"case_id": case_id}).mappings()]


def evidence_dashboard(engine):
    with engine.connect() as connection:
        row = connection.execute(text("""SELECT (SELECT COUNT(*) FROM Cases) AS cases, (SELECT COUNT(*) FROM EvidenceItems) AS evidence_files, (SELECT COUNT(*) FROM ImportedMessages) AS imported_messages, (SELECT COUNT(*) FROM EvidenceItems WHERE IntegrityStatus = 'VERIFIED') AS integrity_verified, (SELECT COUNT(*) FROM EvidenceItems WHERE IntegrityStatus <> 'VERIFIED') AS integrity_violations, (SELECT COUNT(*) FROM EvidenceItems e WHERE EXISTS (SELECT 1 FROM EvidenceItems d WHERE d.OriginalHash = e.OriginalHash AND d.EvidenceItemID <> e.EvidenceItemID)) AS duplicate_files, (SELECT COUNT(*) FROM (SELECT OriginalHash FROM EvidenceItems GROUP BY OriginalHash HAVING COUNT(*) > 1) groups_by_hash) AS duplicate_groups""")).mappings().one()
        return dict(row)
