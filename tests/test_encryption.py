from generator.generate_evidence import generate_records
from forensic.encryption_analysis import classify_messages, encrypted_observations


def test_encryption_classification():
    records, _ = generate_records()
    counts = classify_messages(records)
    assert counts["encrypted"] > 0
    assert len(encrypted_observations(records)) == counts["encrypted"]
    assert all(item["plaintext"] == "NOT AVAILABLE" for item in encrypted_observations(records))


def test_deleted_record_classification():
    records, _ = generate_records()
    assert classify_messages(records)["deleted"] > 0
