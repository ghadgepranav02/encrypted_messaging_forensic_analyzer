from generator.generate_evidence import generate_records
from forensic.analyzer import analyze, findings
from forensic.integrity import evidence_hash, verify_hash
from forensic.report import render_report
from forensic.timeline import build_timeline


def test_report_generation():
    records, attachments = generate_records()
    analysis = analyze(records, attachments, evidence_hash(records, attachments))
    analysis["findings"] = findings(analysis)
    html = render_report("TEST-001", "synthetic.json", analysis, build_timeline(records, attachments), analysis["integrity"])
    assert "TEST-001" in html
    assert "synthetic forensic evidence" in html
