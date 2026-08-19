from forensic.evidence_import import sha256_file


def verify_imported_file(item):
    current_hash = sha256_file(__import__("pathlib").Path(item["StoredOriginalPath"]))
    return current_hash, "VERIFIED" if current_hash == item["OriginalHash"] else "INTEGRITY VIOLATION"