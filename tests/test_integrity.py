from generator.generate_evidence import generate_records
from forensic.integrity import evidence_hash, simulate_tampering, verify_hash


def test_sha256_verification():
    records, attachments = generate_records()
    original_hash = evidence_hash(records, attachments)
    assert len(original_hash) == 64
    assert verify_hash(original_hash, records, attachments)["status"] == "VERIFIED"


def test_tampering_detection():
    records, attachments = generate_records()
    result = simulate_tampering(records, attachments)
    assert result["original_hash"] != result["modified_hash"]
    assert result["status"] == "INTEGRITY VIOLATION"
