from generator.generate_evidence import generate_records
from forensic.metadata import summarize_metadata


def test_generated_message_records_have_metadata():
    records, _ = generate_records()
    summary = summarize_metadata(records)
    assert summary["records"] == 45
    assert summary["users"] == 6
