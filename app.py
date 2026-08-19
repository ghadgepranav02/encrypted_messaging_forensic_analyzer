from datetime import date, datetime
import re

from flask import Flask, flash, redirect, render_template, request, url_for

from config import Config
from database.connection import get_engine, verify_connection
from database import queries
from database import evidence_queries
from forensic.evidence_import import preserve_upload, parse_messages
from forensic.evidence_integrity import verify_imported_file
from forensic.imported_analysis import summarize_imported_messages
from forensic.analyzer import analyze, findings
from forensic.encryption_analysis import encrypted_observations
from forensic.integrity import simulate_tampering
from forensic.report import render_report
from forensic.timeline import build_timeline

app = Flask(__name__)
app.config.from_object(Config)
_engine = None


def engine():
    global _engine
    if _engine is None:
        _engine = get_engine()
    return _engine


def load_analysis():
    active_engine = engine()
    messages = queries.fetch_messages(active_engine)
    attachments = queries.fetch_attachments(active_engine)
    integrity = queries.fetch_integrity(active_engine) or {}
    result = analyze(messages, attachments, integrity.get("OriginalHash"))
    result["findings"] = findings(result)
    return messages, attachments, integrity, result


@app.context_processor
def inject_scope():
    return {"scope_notice": "Authorized local evidence analysis only. Originals are preserved; no accounts, external services, or encryption are accessed."}


@app.route("/")
def dashboard():
    try:
        summary = queries.fetch_dashboard(engine())
        summary.update({f"evidence_{key}": value for key, value in evidence_queries.evidence_dashboard(engine()).items()})
        messages, attachments, integrity, analysis = load_analysis()
        return render_template("dashboard.html", summary=summary, analysis=analysis, integrity=integrity)
    except Exception as error:
        return render_template("dashboard.html", summary=None, analysis=None, integrity=None, error=str(error))


@app.route("/metadata")
def metadata():
    try:
        records = queries.fetch_metadata(engine(), request.args.get("q", ""), request.args.get("status", "ALL"))
        return render_template("metadata.html", records=records, query=request.args.get("q", ""), selected_status=request.args.get("status", "ALL"))
    except Exception as error:
        return render_template("metadata.html", records=[], query="", selected_status="ALL", error=str(error))


@app.route("/encryption")
def encryption():
    try:
        messages, _, _, analysis = load_analysis()
        return render_template("encryption.html", analysis=analysis, observations=encrypted_observations(messages))
    except Exception as error:
        return render_template("encryption.html", analysis=None, observations=[], error=str(error))


@app.route("/timeline")
def timeline():
    try:
        messages = queries.fetch_timeline(engine(), request.args.get("user", "ALL"), request.args.get("status", "ALL"), request.args.get("date", ""))
        attachments = queries.fetch_attachments(engine())
        events = build_timeline(messages, attachments)
        cases_list = evidence_queries.list_cases(engine())
        if cases_list:
            case_id = request.args.get("case_id", "") or cases_list[0]["CaseID"]
            events.extend(build_timeline(evidence_queries.imported_timeline(engine(), case_id)))
            events.sort(key=lambda event: event["timestamp"])
        return render_template("timeline.html", events=events, selected_user=request.args.get("user", "ALL"), selected_status=request.args.get("status", "ALL"))
    except Exception as error:
        return render_template("timeline.html", events=[], selected_user="ALL", selected_status="ALL", error=str(error))


@app.route("/attachments")
def attachments():
    try:
        return render_template("attachments.html", attachments=queries.fetch_attachments(engine()))
    except Exception as error:
        return render_template("attachments.html", attachments=[], error=str(error))


@app.route("/integrity", methods=["GET", "POST"])
def integrity():
    try:
        messages, attachments, stored, analysis = load_analysis()
        tampering = simulate_tampering(messages, attachments) if request.method == "POST" else None
        return render_template("integrity.html", integrity=analysis["integrity"], tampering=tampering)
    except Exception as error:
        return render_template("integrity.html", integrity=None, tampering=None, error=str(error))


@app.route("/findings")
def finding_view():
    try:
        _, _, integrity, analysis = load_analysis()
        return render_template("findings.html", analysis=analysis, integrity=integrity)
    except Exception as error:
        return render_template("findings.html", analysis=None, integrity=None, error=str(error))


@app.route("/report")
def report():
    try:
        requested_case = request.args.get("case_id", "")
        if requested_case:
            case = evidence_queries.get_case(engine(), requested_case)
            imported = evidence_queries.list_imported_messages(engine(), requested_case)
            imported_summary = summarize_imported_messages(imported)
            case_analysis = {"status_counts": {"total": imported_summary["total"], "encrypted": imported_summary["encrypted"], "plaintext": max(imported_summary["total"] - imported_summary["encrypted"] - imported_summary["unavailable"], 0), "deleted": imported_summary["unavailable"]}, "metadata": {"users": imported_summary["senders"] + imported_summary["receivers"]}, "attachments": 0, "findings": [f"{imported_summary['total']} imported message records analyzed", f"{imported_summary['encrypted']} records marked encrypted", "Decryption: not attempted", "Automated parsing requires investigator verification"]}
            timeline_rows = [{"MessageID": row["ImportedMessageID"], "MessageTimestamp": row["MessageTimestamp"], "Sender": row["Sender"] or "Unknown", "Receiver": row["Receiver"] or "Unknown", "Status": row["Status"]} for row in imported]
            integrity = {"original_hash": "See Evidence Files", "current_hash": "See Evidence Files", "status": "See per-file verification"}
            html = render_report(requested_case, case["CaseName"] if case else requested_case, case_analysis, build_timeline(timeline_rows), integrity)
            evidence_queries.audit(engine(), "Report generated", requested_case, investigator=case["InvestigatorName"] if case else "", result="SUCCESS")
            return html
        messages, attachments, integrity, analysis = load_analysis()
        html = render_report("EMFA-DEMO-001", "synthetic_emfa_evidence.json", analysis, build_timeline(messages, attachments), analysis["integrity"])
        return html
    except Exception as error:
        return render_template("report.html", error=str(error))


@app.route("/health")
def health():
    try:
        verify_connection(engine())
        return {"status": "ok", "database": "Microsoft SQL Server"}
    except Exception as error:
        return {"status": "error", "detail": str(error)}, 503


@app.route("/cases")
def cases():
    try:
        return render_template("cases.html", cases=evidence_queries.list_cases(engine()))
    except Exception as error:
        return render_template("cases.html", cases=[], error=str(error))


@app.route("/cases/create", methods=["GET", "POST"])
def create_case():
    if request.method == "POST":
        try:
            case_id = request.form["case_id"].strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", case_id):
                raise ValueError("Case ID must contain only letters, numbers, underscores, or hyphens.")
            evidence_queries.create_case(engine(), case_id, request.form["case_name"].strip(), request.form.get("description", ""), request.form["investigator"].strip(), datetime.strptime(request.form["investigation_date"], "%Y-%m-%d").date(), request.form.get("evidence_description", ""))
            evidence_queries.audit(engine(), "Case created", case_id, investigator=request.form["investigator"].strip(), result="SUCCESS")
            return redirect(url_for("case_detail", case_id=case_id))
        except Exception as error:
            return render_template("case_create.html", error=str(error))
    return render_template("case_create.html")


@app.route("/cases/<case_id>")
def case_detail(case_id):
    try:
        active_engine = engine()
        return render_template("case_detail.html", case=evidence_queries.get_case(active_engine, case_id), evidence=evidence_queries.list_evidence(active_engine, case_id))
    except Exception as error:
        return render_template("case_detail.html", case={"CaseName": case_id, "CaseID": case_id}, evidence=[], error=str(error))


@app.route("/evidence/import", methods=["GET", "POST"])
def evidence_import():
    active_engine = engine()
    if request.method == "POST":
        case_id = request.form.get("case_id", "")
        case = evidence_queries.get_case(active_engine, case_id)
        if not case:
            return render_template("evidence_import.html", cases=evidence_queries.list_cases(active_engine), error="Select an existing case first.")
        imported = []
        try:
            for upload in request.files.getlist("evidence_files"):
                saved = preserve_upload(upload, app.config["EVIDENCE_ROOT"], case_id)
                rows, mapping, parse_error = parse_messages(saved["path"])
                item_id = evidence_queries.insert_evidence_item(active_engine, {"case_id": case_id, "name": saved["name"], "original_path": str(saved["path"]), "working_path": str(saved["working_path"]), "extension": saved["suffix"], "mime": saved["mime"], "size": saved["size"], "created_at": datetime.fromtimestamp(saved["path"].stat().st_ctime), "modified_at": datetime.fromtimestamp(saved["path"].stat().st_mtime), "hash": saved["hash"], "parse_status": parse_error or f"Parsed {len(rows)} rows; mapping={mapping}"})
                evidence_queries.insert_hash(active_engine, item_id, saved["hash"], saved["hash"], "VERIFIED")
                if rows:
                    evidence_queries.insert_messages(active_engine, case_id, item_id, rows)
                evidence_queries.audit(active_engine, "Evidence imported", case_id, item_id, case["InvestigatorName"], "SUCCESS", f"SHA-256 calculated; {len(rows)} message rows parsed")
                imported.append(saved["name"])
            flash(f"Imported {len(imported)} evidence file(s): {', '.join(imported)}", "success")
            return redirect(url_for("evidence_files", case_id=case_id))
        except Exception as error:
            return render_template("evidence_import.html", cases=evidence_queries.list_cases(active_engine), error=str(error))
    return render_template("evidence_import.html", cases=evidence_queries.list_cases(active_engine))


@app.route("/evidence/files")
def evidence_files():
    try:
        active_engine = engine()
        selected_case = request.args.get("case_id", "")
        return render_template("evidence_files.html", items=evidence_queries.list_evidence(active_engine, selected_case, request.args.get("mime", ""), request.args.get("hash", "")), cases=evidence_queries.list_cases(active_engine), selected_case=selected_case)
    except Exception as error:
        return render_template("evidence_files.html", items=[], cases=[], selected_case="", error=str(error))


@app.route("/evidence/<int:evidence_id>")
def evidence_detail(evidence_id):
    try:
        item = evidence_queries.get_evidence(engine(), evidence_id)
        if item:
            current_hash, status = verify_imported_file(item)
            evidence_queries.update_integrity(engine(), evidence_id, current_hash, status)
            item["CurrentHash"] = current_hash
            item["IntegrityStatus"] = status
            evidence_queries.audit(engine(), "Integrity checked", item["CaseID"], evidence_id, result=status, details="Original file hash compared with current file hash")
        return render_template("evidence_detail.html", item=item)
    except Exception as error:
        return render_template("evidence_detail.html", item=None, error=str(error))


@app.route("/dashboard")
def dashboard_alias():
    return dashboard()


@app.route("/tampering", methods=["GET", "POST"])
def tampering():
    return integrity()


@app.route("/messages")
def imported_messages():
    try:
        case_id = request.args.get("case_id", "")
        cases_list = evidence_queries.list_cases(engine())
        selected_case = case_id or (cases_list[0]["CaseID"] if cases_list else "")
        return render_template("messages.html", messages=evidence_queries.list_imported_messages(engine(), selected_case), cases=cases_list, selected_case=selected_case)
    except Exception as error:
        return render_template("messages.html", messages=[], cases=[], selected_case="", error=str(error))


@app.route("/messages/analysis")
def imported_message_analysis():
    try:
        cases_list = evidence_queries.list_cases(engine())
        case_id = request.args.get("case_id", "") or (cases_list[0]["CaseID"] if cases_list else "")
        return render_template("message_analysis.html", analysis=summarize_imported_messages(evidence_queries.list_imported_messages(engine(), case_id)), cases=cases_list, selected_case=case_id)
    except Exception as error:
        return render_template("message_analysis.html", analysis=None, error=str(error))


@app.route("/network")
def network():
    try:
        cases_list = evidence_queries.list_cases(engine())
        case_id = request.args.get("case_id", "") or (cases_list[0]["CaseID"] if cases_list else "")
        return render_template("network.html", pairs=evidence_queries.communication_pairs(engine(), case_id))
    except Exception as error:
        return render_template("network.html", pairs=[], error=str(error))


@app.route("/search")
def search():
    try:
        cases_list = evidence_queries.list_cases(engine())
        case_id = request.args.get("case_id", "") or (cases_list[0]["CaseID"] if cases_list else "")
        query = request.args.get("q", "").strip()
        return render_template("search.html", results=evidence_queries.search_messages(engine(), case_id, query) if query else [], query=query)
    except Exception as error:
        return render_template("search.html", results=[], query="", error=str(error))


@app.route("/audit-log")
def audit_log():
    try:
        return render_template("audit_log.html", entries=evidence_queries.list_audit(engine(), request.args.get("case_id", "")))
    except Exception as error:
        return render_template("audit_log.html", entries=[], error=str(error))


if __name__ == "__main__":
    app.run(debug=True)
