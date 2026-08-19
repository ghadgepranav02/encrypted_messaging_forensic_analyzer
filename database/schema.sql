IF DB_ID(N'EncryptedMessagingForensics') IS NULL
BEGIN
    CREATE DATABASE EncryptedMessagingForensics;
END;
GO

USE EncryptedMessagingForensics;
GO

IF OBJECT_ID(N'dbo.EvidenceIntegrity', N'U') IS NOT NULL DROP TABLE dbo.EvidenceIntegrity;
IF OBJECT_ID(N'dbo.Messages', N'U') IS NOT NULL DROP TABLE dbo.Messages;
IF OBJECT_ID(N'dbo.Attachments', N'U') IS NOT NULL DROP TABLE dbo.Attachments;
IF OBJECT_ID(N'dbo.EvidenceFiles', N'U') IS NOT NULL DROP TABLE dbo.EvidenceFiles;
IF OBJECT_ID(N'dbo.Users', N'U') IS NOT NULL DROP TABLE dbo.Users;
GO

CREATE TABLE dbo.Users (
    UserID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Users PRIMARY KEY,
    Username NVARCHAR(80) NOT NULL CONSTRAINT UQ_Users_Username UNIQUE,
    CreatedAt DATETIME2(0) NOT NULL CONSTRAINT DF_Users_CreatedAt DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.Attachments (
    AttachmentID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Attachments PRIMARY KEY,
    FileName NVARCHAR(255) NOT NULL,
    FileType NVARCHAR(80) NOT NULL,
    FileSize BIGINT NOT NULL CONSTRAINT CK_Attachments_FileSize CHECK (FileSize >= 0),
    SHA256Hash CHAR(64) NOT NULL CONSTRAINT CK_Attachments_SHA256 CHECK (LEN(SHA256Hash) = 64),
    CreatedAt DATETIME2(0) NOT NULL
);

CREATE TABLE dbo.Messages (
    MessageID NVARCHAR(20) NOT NULL CONSTRAINT PK_Messages PRIMARY KEY,
    SenderID INT NOT NULL,
    ReceiverID INT NOT NULL,
    MessageTimestamp DATETIME2(0) NOT NULL,
    MessageContent NVARCHAR(MAX) NULL,
    Ciphertext NVARCHAR(MAX) NULL,
    Status VARCHAR(12) NOT NULL CONSTRAINT CK_Messages_Status CHECK (Status IN ('PLAINTEXT','ENCRYPTED','DELETED')),
    AttachmentID INT NULL,
    CreatedAt DATETIME2(0) NOT NULL CONSTRAINT DF_Messages_CreatedAt DEFAULT SYSUTCDATETIME(),
    CONSTRAINT FK_Messages_Sender FOREIGN KEY (SenderID) REFERENCES dbo.Users(UserID),
    CONSTRAINT FK_Messages_Receiver FOREIGN KEY (ReceiverID) REFERENCES dbo.Users(UserID),
    CONSTRAINT FK_Messages_Attachment FOREIGN KEY (AttachmentID) REFERENCES dbo.Attachments(AttachmentID),
    CONSTRAINT CK_Messages_ContentByStatus CHECK (
        (Status = 'PLAINTEXT' AND MessageContent IS NOT NULL AND Ciphertext IS NULL) OR
        (Status = 'ENCRYPTED' AND MessageContent IS NULL AND Ciphertext IS NOT NULL) OR
        (Status = 'DELETED' AND MessageContent IS NULL AND Ciphertext IS NULL)
    )
);

CREATE TABLE dbo.EvidenceFiles (
    EvidenceID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_EvidenceFiles PRIMARY KEY,
    EvidenceName NVARCHAR(255) NOT NULL,
    EvidenceType NVARCHAR(80) NOT NULL,
    FilePath NVARCHAR(500) NOT NULL,
    AcquisitionTimestamp DATETIME2(0) NOT NULL,
    Description NVARCHAR(1000) NOT NULL
);

CREATE TABLE dbo.EvidenceIntegrity (
    IntegrityID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_EvidenceIntegrity PRIMARY KEY,
    EvidenceID INT NOT NULL,
    HashAlgorithm VARCHAR(20) NOT NULL CONSTRAINT DF_EvidenceIntegrity_Algorithm DEFAULT 'SHA-256',
    OriginalHash CHAR(64) NOT NULL,
    CurrentHash CHAR(64) NOT NULL,
    VerificationStatus VARCHAR(30) NOT NULL,
    VerifiedAt DATETIME2(0) NOT NULL,
    CONSTRAINT FK_EvidenceIntegrity_Evidence FOREIGN KEY (EvidenceID) REFERENCES dbo.EvidenceFiles(EvidenceID)
);

CREATE INDEX IX_Messages_Timestamp ON dbo.Messages(MessageTimestamp);
CREATE INDEX IX_Messages_Status ON dbo.Messages(Status);
CREATE INDEX IX_Messages_SenderReceiver ON dbo.Messages(SenderID, ReceiverID);
CREATE INDEX IX_EvidenceIntegrity_EvidenceID ON dbo.EvidenceIntegrity(EvidenceID);
GO

/* Authorized local evidence extension. These tables preserve the existing synthetic schema. */
IF OBJECT_ID(N'dbo.Cases', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Cases (
        CaseID NVARCHAR(60) NOT NULL CONSTRAINT PK_Cases PRIMARY KEY,
        CaseName NVARCHAR(200) NOT NULL,
        Description NVARCHAR(2000) NULL,
        InvestigatorName NVARCHAR(120) NOT NULL,
        InvestigationDate DATE NOT NULL,
        EvidenceDescription NVARCHAR(2000) NULL,
        CreatedAt DATETIME2(0) NOT NULL CONSTRAINT DF_Cases_CreatedAt DEFAULT SYSUTCDATETIME()
    );
END;
GO

IF OBJECT_ID(N'dbo.EvidenceItems', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.EvidenceItems (
        EvidenceItemID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_EvidenceItems PRIMARY KEY,
        CaseID NVARCHAR(60) NOT NULL,
        OriginalName NVARCHAR(255) NOT NULL,
        StoredOriginalPath NVARCHAR(1000) NOT NULL,
        WorkingPath NVARCHAR(1000) NOT NULL,
        Extension VARCHAR(12) NOT NULL,
        MimeType NVARCHAR(120) NOT NULL,
        FileSize BIGINT NOT NULL CONSTRAINT CK_EvidenceItems_FileSize CHECK (FileSize > 0),
        CreatedAt DATETIME2(0) NULL,
        ModifiedAt DATETIME2(0) NULL,
        ImportedAt DATETIME2(0) NOT NULL CONSTRAINT DF_EvidenceItems_ImportedAt DEFAULT SYSUTCDATETIME(),
        OriginalHash CHAR(64) NOT NULL CONSTRAINT CK_EvidenceItems_OriginalHash CHECK (LEN(OriginalHash) = 64),
        IntegrityStatus VARCHAR(30) NOT NULL CONSTRAINT DF_EvidenceItems_Integrity DEFAULT 'VERIFIED',
        ParseStatus NVARCHAR(500) NULL,
        CONSTRAINT FK_EvidenceItems_Case FOREIGN KEY (CaseID) REFERENCES dbo.Cases(CaseID)
    );
END;
GO

IF OBJECT_ID(N'dbo.EvidenceHashes', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.EvidenceHashes (
        HashID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_EvidenceHashes PRIMARY KEY,
        EvidenceItemID INT NOT NULL,
        HashAlgorithm VARCHAR(20) NOT NULL CONSTRAINT DF_EvidenceHashes_Algorithm DEFAULT 'SHA-256',
        OriginalHash CHAR(64) NOT NULL,
        CurrentHash CHAR(64) NOT NULL,
        VerificationStatus VARCHAR(30) NOT NULL,
        VerifiedAt DATETIME2(0) NOT NULL CONSTRAINT DF_EvidenceHashes_VerifiedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT FK_EvidenceHashes_Item FOREIGN KEY (EvidenceItemID) REFERENCES dbo.EvidenceItems(EvidenceItemID)
    );
END;
GO

IF OBJECT_ID(N'dbo.AuditLogs', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AuditLogs (
        AuditID BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AuditLogs PRIMARY KEY,
        Action NVARCHAR(100) NOT NULL,
        CaseID NVARCHAR(60) NULL,
        EvidenceItemID INT NULL,
        InvestigatorName NVARCHAR(120) NULL,
        Result NVARCHAR(100) NULL,
        Details NVARCHAR(2000) NULL,
        CreatedAt DATETIME2(0) NOT NULL CONSTRAINT DF_AuditLogs_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT FK_AuditLogs_Case FOREIGN KEY (CaseID) REFERENCES dbo.Cases(CaseID),
        CONSTRAINT FK_AuditLogs_Item FOREIGN KEY (EvidenceItemID) REFERENCES dbo.EvidenceItems(EvidenceItemID)
    );
END;
GO

IF OBJECT_ID(N'dbo.ImportedMessages', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ImportedMessages (
        ImportedMessageID BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_ImportedMessages PRIMARY KEY,
        CaseID NVARCHAR(60) NOT NULL,
        EvidenceItemID INT NOT NULL,
        SourceRow INT NULL,
        Sender NVARCHAR(255) NULL,
        Receiver NVARCHAR(255) NULL,
        MessageTimestamp DATETIME2(0) NULL,
        MessageContent NVARCHAR(MAX) NULL,
        Status VARCHAR(12) NOT NULL CONSTRAINT DF_ImportedMessages_Status DEFAULT 'PLAINTEXT',
        AttachmentName NVARCHAR(255) NULL,
        ImportedAt DATETIME2(0) NOT NULL CONSTRAINT DF_ImportedMessages_ImportedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT FK_ImportedMessages_Case FOREIGN KEY (CaseID) REFERENCES dbo.Cases(CaseID),
        CONSTRAINT FK_ImportedMessages_Item FOREIGN KEY (EvidenceItemID) REFERENCES dbo.EvidenceItems(EvidenceItemID)
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_EvidenceItems_Case' AND object_id = OBJECT_ID(N'dbo.EvidenceItems')) CREATE INDEX IX_EvidenceItems_Case ON dbo.EvidenceItems(CaseID);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_EvidenceItems_Hash' AND object_id = OBJECT_ID(N'dbo.EvidenceItems')) CREATE INDEX IX_EvidenceItems_Hash ON dbo.EvidenceItems(OriginalHash);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_ImportedMessages_CaseTime' AND object_id = OBJECT_ID(N'dbo.ImportedMessages')) CREATE INDEX IX_ImportedMessages_CaseTime ON dbo.ImportedMessages(CaseID, MessageTimestamp);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_AuditLogs_CaseTime' AND object_id = OBJECT_ID(N'dbo.AuditLogs')) CREATE INDEX IX_AuditLogs_CaseTime ON dbo.AuditLogs(CaseID, CreatedAt);
GO
