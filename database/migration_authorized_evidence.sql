/* Run this script in EncryptedMessagingForensics to add the authorized evidence workflow.
   It preserves all existing synthetic tables and rows. */
USE EncryptedMessagingForensics;

IF OBJECT_ID(N'dbo.Cases', N'U') IS NULL
    CREATE TABLE dbo.Cases (CaseID NVARCHAR(60) NOT NULL CONSTRAINT PK_Cases PRIMARY KEY, CaseName NVARCHAR(200) NOT NULL, Description NVARCHAR(2000) NULL, InvestigatorName NVARCHAR(120) NOT NULL, InvestigationDate DATE NOT NULL, EvidenceDescription NVARCHAR(2000) NULL, CreatedAt DATETIME2(0) NOT NULL CONSTRAINT DF_Cases_CreatedAt DEFAULT SYSUTCDATETIME());

IF OBJECT_ID(N'dbo.EvidenceItems', N'U') IS NULL
    CREATE TABLE dbo.EvidenceItems (EvidenceItemID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_EvidenceItems PRIMARY KEY, CaseID NVARCHAR(60) NOT NULL, OriginalName NVARCHAR(255) NOT NULL, StoredOriginalPath NVARCHAR(1000) NOT NULL, WorkingPath NVARCHAR(1000) NOT NULL, Extension VARCHAR(12) NOT NULL, MimeType NVARCHAR(120) NOT NULL, FileSize BIGINT NOT NULL CONSTRAINT CK_EvidenceItems_FileSize CHECK (FileSize > 0), CreatedAt DATETIME2(0) NULL, ModifiedAt DATETIME2(0) NULL, ImportedAt DATETIME2(0) NOT NULL CONSTRAINT DF_EvidenceItems_ImportedAt DEFAULT SYSUTCDATETIME(), OriginalHash CHAR(64) NOT NULL CONSTRAINT CK_EvidenceItems_OriginalHash CHECK (LEN(OriginalHash) = 64), IntegrityStatus VARCHAR(30) NOT NULL CONSTRAINT DF_EvidenceItems_Integrity DEFAULT 'VERIFIED', ParseStatus NVARCHAR(500) NULL, CONSTRAINT FK_EvidenceItems_Case FOREIGN KEY (CaseID) REFERENCES dbo.Cases(CaseID));

IF OBJECT_ID(N'dbo.EvidenceHashes', N'U') IS NULL
    CREATE TABLE dbo.EvidenceHashes (HashID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_EvidenceHashes PRIMARY KEY, EvidenceItemID INT NOT NULL, HashAlgorithm VARCHAR(20) NOT NULL CONSTRAINT DF_EvidenceHashes_Algorithm DEFAULT 'SHA-256', OriginalHash CHAR(64) NOT NULL, CurrentHash CHAR(64) NOT NULL, VerificationStatus VARCHAR(30) NOT NULL, VerifiedAt DATETIME2(0) NOT NULL CONSTRAINT DF_EvidenceHashes_VerifiedAt DEFAULT SYSUTCDATETIME(), CONSTRAINT FK_EvidenceHashes_Item FOREIGN KEY (EvidenceItemID) REFERENCES dbo.EvidenceItems(EvidenceItemID));

IF OBJECT_ID(N'dbo.AuditLogs', N'U') IS NULL
    CREATE TABLE dbo.AuditLogs (AuditID BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AuditLogs PRIMARY KEY, Action NVARCHAR(100) NOT NULL, CaseID NVARCHAR(60) NULL, EvidenceItemID INT NULL, InvestigatorName NVARCHAR(120) NULL, Result NVARCHAR(100) NULL, Details NVARCHAR(2000) NULL, CreatedAt DATETIME2(0) NOT NULL CONSTRAINT DF_AuditLogs_CreatedAt DEFAULT SYSUTCDATETIME(), CONSTRAINT FK_AuditLogs_Case FOREIGN KEY (CaseID) REFERENCES dbo.Cases(CaseID), CONSTRAINT FK_AuditLogs_Item FOREIGN KEY (EvidenceItemID) REFERENCES dbo.EvidenceItems(EvidenceItemID));

IF OBJECT_ID(N'dbo.ImportedMessages', N'U') IS NULL
    CREATE TABLE dbo.ImportedMessages (ImportedMessageID BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_ImportedMessages PRIMARY KEY, CaseID NVARCHAR(60) NOT NULL, EvidenceItemID INT NOT NULL, SourceRow INT NULL, Sender NVARCHAR(255) NULL, Receiver NVARCHAR(255) NULL, MessageTimestamp DATETIME2(0) NULL, MessageContent NVARCHAR(MAX) NULL, Status VARCHAR(12) NOT NULL CONSTRAINT DF_ImportedMessages_Status DEFAULT 'PLAINTEXT', AttachmentName NVARCHAR(255) NULL, ImportedAt DATETIME2(0) NOT NULL CONSTRAINT DF_ImportedMessages_ImportedAt DEFAULT SYSUTCDATETIME(), CONSTRAINT FK_ImportedMessages_Case FOREIGN KEY (CaseID) REFERENCES dbo.Cases(CaseID), CONSTRAINT FK_ImportedMessages_Item FOREIGN KEY (EvidenceItemID) REFERENCES dbo.EvidenceItems(EvidenceItemID));

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_EvidenceItems_Case' AND object_id = OBJECT_ID(N'dbo.EvidenceItems')) CREATE INDEX IX_EvidenceItems_Case ON dbo.EvidenceItems(CaseID);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_EvidenceItems_Hash' AND object_id = OBJECT_ID(N'dbo.EvidenceItems')) CREATE INDEX IX_EvidenceItems_Hash ON dbo.EvidenceItems(OriginalHash);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_ImportedMessages_CaseTime' AND object_id = OBJECT_ID(N'dbo.ImportedMessages')) CREATE INDEX IX_ImportedMessages_CaseTime ON dbo.ImportedMessages(CaseID, MessageTimestamp);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_AuditLogs_CaseTime' AND object_id = OBJECT_ID(N'dbo.AuditLogs')) CREATE INDEX IX_AuditLogs_CaseTime ON dbo.AuditLogs(CaseID, CreatedAt);