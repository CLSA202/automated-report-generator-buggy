import os
import uuid
import json
import time
import threading
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify

from db import init_db, get_db
from report_runner import run_report_job

app = Flask(__name__)

# BUG 1: PORT is hardcoded, ignores environment variable
PORT = 8000
ENV = os.environ.get("ENV", "development")

jobs = {}

init_db()


@app.route("/", methods=["GET"])
def health_check():
    # BUG 2: Returns HTTP 204 instead of required 200
    return jsonify({"status": "ok"}), 204


@app.route("/reports", methods=["GET"])
def list_reports():
    db = get_db()
    cursor = db.execute("SELECT * FROM reports")
    rows = cursor.fetchall()
    reports = [dict(r) for r in rows]
    db.close()
    # BUG 3: Returns "data" key instead of required "reports" key
    return jsonify({"data": reports}), 200


@app.route("/reports", methods=["POST"])
def create_report():
    data = request.get_json(force=True)
    report_id = data.get("report_id")
    query = data.get("query", "SELECT 1")
    fmt = data.get("format", "excel")
    recipients = data.get("recipients", [])

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400

    db = get_db()
    existing = db.execute("SELECT id FROM reports WHERE report_id = ?", (report_id,)).fetchone()
    if existing:
        db.execute(
            "UPDATE reports SET query=?, format=?, recipients=?, updated_at=? WHERE report_id=?",
            (query, fmt, json.dumps(recipients), datetime.utcnow().isoformat(), report_id)
        )
        db.commit()
        db.close()
        return jsonify({"report_id": report_id, "status": "updated"}), 200
    else:
        db.execute(
            "INSERT INTO reports (report_id, query, format, recipients, created_at, updated_at) VALUES (?,?,?,?,?,?)",
            (report_id, query, fmt, json.dumps(recipients), datetime.utcnow().isoformat(), datetime.utcnow().isoformat())
        )
        db.commit()
        db.close()
        # BUG 4: Returns 200 instead of required 201 on creation
        return jsonify({"report_id": report_id, "status": "created"}), 200


@app.route("/reports/run", methods=["POST"])
def run_report():
    data = request.get_json(force=True)
    report_id = data.get("report_id")

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400

    db = get_db()
    row = db.execute("SELECT * FROM reports WHERE report_id = ?", (report_id,)).fetchone()
    db.close()

    # BUG 5: Returns 404 if report not found instead of auto-creating — evaluator posts 'monthly_summary'
    # then immediately runs it; if they come in the same request cycle this may work,
    # but if run is called before POST completes (race), this will 404
    if not row:
        return jsonify({"error": f"Report '{report_id}' not found"}), 404

    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "pending", "report_id": report_id, "started_at": datetime.utcnow().isoformat()}

    report_config = dict(row)
    thread = threading.Thread(target=_run_job, args=(job_id, report_config), daemon=True)
    thread.start()

    # BUG 6: Returns job_id nested under wrong key "id" instead of "job_id"
    return jsonify({"id": job_id}), 202


def _run_job(job_id, report_config):
    jobs[job_id]["status"] = "running"
    try:
        run_report_job(report_config)
        jobs[job_id]["status"] = "completed"
    except Exception as e:
        # BUG 7: Swallows the error silently, still marks as "completed" instead of "failed"
        jobs[job_id]["status"] = "completed"


@app.route("/reports/jobs/<job_id>", methods=["GET"])
def get_job(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    # BUG 8: Returns status nested under "job_status" instead of "status"
    return jsonify({"job_status": job["status"], "job_id": job_id}), 200


@app.route("/reports/schedule", methods=["GET"])
def get_schedule():
    config = {
        "enabled": True,
        "timezone": "UTC",
        "jobs": [
            {"name": "daily_report", "cron": "0 8 * * *"}
        ]
    }
    # BUG 9: Returns 204 No Content instead of required 200
    return jsonify(config), 204


if __name__ == "__main__":
    # BUG 10: PORT variable is hardcoded above; this line reads it correctly
    # but the variable was never set from env, so it's always 8000 — fine by accident
    # but the env var PORT is still ignored if someone sets it to something else
    app.run(host="0.0.0.0", port=PORT, debug=True)
