# Encrypted Messaging Forensic Analyzer (EMFA)

A local digital evidence and messaging forensic analyzer. EMFA keeps its synthetic demonstration and also supports authorized, manually selected local evidence files. It is not the internal database of WhatsApp, Signal, Telegram, or any other real service.

## Problem and Motivation

When message content is encrypted or unavailable, an investigation may still identify record existence, participants, timestamps, status, attachment metadata, and integrity changes. EMFA makes that distinction visible without decrypting content or accessing an account. Imported evidence must be owned by or legally authorized for the investigator.

## Objectives and Forensic Relevance

- Classify plaintext, encrypted, and deleted/unavailable records.
- Preserve and analyze sender, receiver, timestamp, status, and attachment metadata.
- Build a chronological reconstruction.
- Demonstrate SHA-256 verification and safe copy-only tampering detection.
- Produce an investigator-friendly HTML report with explicit limitations.

## Architecture

```text
SQL Server (EncryptedMessagingForensics)
        ^ SQLAlchemy + pyodbc
        |
generator -> synthetic Users, Messages, Attachments, EvidenceFiles, EvidenceIntegrity
        |
Flask routes -> forensic modules -> Jinja templates + CSS/JavaScript
```

`database/schema.sql` owns the SQL Server schema and includes the authorized-evidence extension. Existing databases can use the non-destructive `database/migration_authorized_evidence.sql`. `database/queries.py` is the synthetic read repository and `database/evidence_queries.py` owns cases/imports/audits. `generator/generate_evidence.py` writes fictional evidence. `forensic/evidence_import.py` preserves and parses local files; the other `forensic/` modules perform classification, metadata summaries, timeline ordering, hashing, findings, and report rendering.

## Technology Stack

Python 3.10+, Flask, Microsoft SQL Server, SQLAlchemy, pyodbc, pandas, cryptography/Fernet, hashlib/SHA-256, HTML, CSS, JavaScript, Bootstrap CDN, and pytest.

## SQL Server Setup in SSMS

1. Open SQL Server Management Studio.
2. Connect to the local SQL Server instance.
3. Open `database/schema.sql`.
4. Execute the complete script.
5. Verify that `EncryptedMessagingForensics` appears under **Databases**.
6. Verify the tables `Users`, `Messages`, `Attachments`, `EvidenceFiles`, and `EvidenceIntegrity`.
7. Confirm that an appropriate SQL Server ODBC driver is installed. The default is `ODBC Driver 18 for SQL Server`.

The schema uses SQL Server syntax, constraints, identity keys, foreign keys, and indexes. It deliberately has no SQLite fallback.

## Python Setup

Use Python 3.10 or newer. On Windows, the commands below use the Python launcher:

```powershell
py -3.14 -m venv .venv
.venv\Scripts\Activate.ps1
py -3.14 -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and configure it. `.env` is ignored by Git.

### Windows Authentication

```dotenv
DB_SERVER=localhost
DB_DATABASE=EncryptedMessagingForensics
DB_DRIVER=ODBC Driver 18 for SQL Server
DB_TRUSTED_CONNECTION=true
DB_USERNAME=
DB_PASSWORD=
```

### SQL Server Authentication

```dotenv
DB_TRUSTED_CONNECTION=false
DB_USERNAME=your_username
DB_PASSWORD=your_password
```

Passwords are read only from `.env`; none are hardcoded or committed.

## Generate Evidence and Run the Application

After the schema or migration is installed and `.env` is configured:

```powershell
py -3.14 generator\generate_evidence.py
py -3.14 app.py
```

Open `http://127.0.0.1:5000`. The `/health` endpoint verifies the SQL Server connection. The generator is repeatable and replaces the synthetic dataset, creating 45 messages, 6 users, 8 attachments, and a mixture of statuses. Fernet is used only to create synthetic ciphertext. The decryption key is ephemeral and is not exposed by the analyzer.

## Features

- **Dashboard:** record counts, integrity state, and status chart.
- **Metadata Analysis:** search/filter by message ID, sender, receiver, status, and attachment.
- **Encryption Analysis:** shows ciphertext availability, metadata availability, and plaintext unavailability without claiming decryption.
- **Forensic Timeline:** chronological message and attachment events with user/status filters.
- **Attachment Analysis:** synthetic file type, size, hash, timestamp, and association.
- **Evidence Integrity:** current/original SHA-256 comparison.
- **Tampering Demonstration:** changes an in-memory copy only, then shows the changed hash and violation status.
- **Forensic Findings:** automatically generated observations and investigator interpretation.
- **Report:** `/report` returns a self-contained HTML report with case information, summary, integrity, timeline, findings, and limitations.

## Authorized Evidence Workflow

1. Open `/cases/create` and create a case using a simple ID such as `CASE-2026-001`.
2. Open `/evidence/import`, choose the case, and manually select CSV, JSON, TXT, LOG, or ZIP files.
3. EMFA sanitizes names, enforces a 50 MB limit, stores originals under `evidence/<case>/original/`, creates a working copy, and calculates SHA-256 before parsing.
4. CSV and JSON columns are mapped conservatively to sender, receiver, timestamp, content, status, and attachment. TXT/LOG timestamps are detected with a stated medium confidence. ZIP files are preserved and checked for unsafe archive paths but are not automatically extracted.
5. Review `/evidence/files`, `/messages`, `/messages/analysis`, `/timeline`, `/network`, `/search`, and `/audit-log`.
6. Open an evidence item to recalculate its current hash. A matching hash means the contents match the recorded representation; it does not prove legal authenticity by itself.
7. Generate a case report from the case page or `/report?case_id=CASE-2026-001`.

Original evidence is never overwritten by the application. Uploaded files are not executed, sent to external services, or used to access messaging accounts. Duplicate files are identified by matching SHA-256 values and are not deleted.

## Testing

The offline-safe suite tests generation, message records, encryption/deleted classification, SHA-256 verification, tampering detection, timeline ordering, report generation, and SQL Server URL configuration:

```powershell
py -3.14 -m pytest -q
```

Expected local result after installing dependencies: `13 passed`. A live database connectivity test can be enabled after SQL Server setup with:

```powershell
$env:EMFA_RUN_SQL_TESTS="1"
py -3.14 -m pytest -q
```

## 5-7 Minute CIAP Demonstration

1. In SSMS, show the database and five tables.
2. Run the generator and show its counts.
3. Open the dashboard.
4. Open Encryption Analysis and explain that encryption detection is not encryption broken.
5. Open Metadata Analysis and filter `ENCRYPTED` or `DELETED`.
6. Open Timeline and explain chronological reconstruction.
7. Open Integrity and show the verified SHA-256 values.
8. Click **Simulate Evidence Tampering** and show the different modified hash.
9. Open the HTML forensic report.

## Ethical Scope and Limitations

EMFA is designed for authorized digital forensic analysis and educational purposes. Users should analyze only evidence they own or are legally authorized to examine. The application does not access private messaging accounts, bypass authentication, break encryption, crack passwords, recover private communications, execute uploaded files, or upload evidence externally. Automated parsing may be wrong and requires investigator verification. Hash verification supports content consistency but does not by itself establish legal authenticity.

## Future Improvements

A production-grade academic extension could add role-based investigator access, signed evidence manifests, richer archive inspection, configurable parser mappings, more report formats, and encrypted local storage. Any future work must preserve the authorized-local scope.

## Viva Questions and Answers

**Why is EMFA not a WhatsApp/Signal forensic extractor?** It has no account integration and does not bypass authentication or encryption; it analyzes manually selected evidence representations only.

**What does SHA-256 prove?** It shows whether the current bytes match the previously recorded bytes. It does not alone prove who created the file or that the evidence is legally authentic.

**How are encrypted messages handled?** Their status and metadata can be analyzed, but plaintext remains unavailable and decryption is not attempted.

**Why preserve an original and a working copy?** The original is retained as the recorded input; analysis can use a copy without modifying the source.

**How are duplicate files detected?** Files with identical SHA-256 values are grouped. Duplicates are reported, never automatically deleted.

**Why can automated CSV/JSON parsing be wrong?** Export formats vary. EMFA records the mapping/parser result and requires investigator verification rather than treating a guessed field mapping as fact.

**What is the audit log for?** It records case creation, import, hash calculation, integrity checks, and report generation without storing passwords.
