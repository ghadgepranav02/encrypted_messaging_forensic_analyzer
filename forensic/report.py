from datetime import date
from html import escape

LIMITATIONS = "Only synthetic forensic evidence or user-provided authorized evidence is analyzed. EMFA does not access messaging accounts, bypass authentication, intercept communications, crack passwords, execute uploaded files, or recover encrypted plaintext. Automated parsing requires investigator verification, and a matching SHA-256 hash supports content consistency but does not by itself establish legal authenticity."


def render_report(case_id, evidence_name, analysis, timeline, integrity):
    counts = analysis["status_counts"]
    finding_items = "".join(f"<li>{escape(item)}</li>" for item in analysis.get("findings", []))
    timeline_items = "".join(
        f"<li><strong>{escape(str(event['timestamp']))}</strong> - {escape(event['title'])}: {escape(event['description'])}</li>"
        for event in timeline
    )
    return f"""<!doctype html><html><head><meta charset='utf-8'><title>EMFA Report {escape(case_id)}</title><style>body{{font-family:Segoe UI, sans-serif;max-width:900px;margin:40px auto;color:#17202a}}h1{{color:#0b3d5c}}section{{border-top:1px solid #ccd6dd;padding:16px 0}}li{{margin:8px 0}}.warning{{color:#9b2c2c}}</style></head><body>
<h1>Encrypted Messaging Forensic Analyzer</h1><p><strong>Controlled forensic simulation</strong></p>
<section><h2>Case Information</h2><p>Case ID: {escape(case_id)}<br>Investigation Date: {date.today()}<br>Evidence Name: {escape(evidence_name)}</p></section>
<section><h2>Evidence Summary</h2><p>Total: {counts['total']} | Encrypted: {counts['encrypted']} | Plaintext: {counts['plaintext']} | Deleted: {counts['deleted']} | Attachments: {analysis['attachments']} | Users: {analysis['metadata']['users']}</p></section>
<section><h2>Integrity Verification</h2><p>SHA-256<br>Original: {escape(integrity.get('original_hash', 'Unavailable'))}<br>Current: {escape(integrity.get('current_hash', 'Unavailable'))}<br>Status: {escape(integrity.get('status', 'Unavailable'))}</p></section>
<section><h2>Timeline</h2><ul>{timeline_items}</ul></section><section><h2>Findings</h2><ul>{finding_items}</ul></section><section><h2>Limitations</h2><p class='warning'>{LIMITATIONS}</p></section>
</body></html>"""
