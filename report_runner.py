import os
import json
import sqlite3
import tempfile
from datetime import datetime

try:
    import openpyxl
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

DB_PATH = "reports.db"
ENV = os.environ.get("ENV", "development")


def run_report_job(report_config):
    report_id = report_config["report_id"]
    query = report_config.get("query", "SELECT 1 AS result")
    fmt = report_config.get("format", "excel").lower()
    recipients_raw = report_config.get("recipients", "[]")

    if isinstance(recipients_raw, str):
        try:
            recipients = json.loads(recipients_raw)
        except Exception:
            recipients = []
    else:
        recipients = recipients_raw or []

    rows, columns = execute_query(query)

    # BUG: always generates excel regardless of requested format
    output_path = generate_excel(report_id, rows, columns)

    return output_path


def execute_query(query):
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(query)
        rows = [dict(r) for r in cursor.fetchall()]
        columns = [d[0] for d in cursor.description] if cursor.description else []
        conn.close()
        return rows, columns
    except Exception as e:
        # BUG: re-raises instead of returning safe fallback — causes job thread to crash
        raise


def generate_excel(report_id, rows, columns):
    if not EXCEL_AVAILABLE:
        # BUG: raises instead of falling back gracefully
        raise RuntimeError("openpyxl not installed")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = report_id[:31]

    for col_idx, col_name in enumerate(columns, start=1):
        ws.cell(row=1, column=col_idx, value=col_name)

    for row_idx, row in enumerate(rows, start=2):
        for col_idx, col_name in enumerate(columns, start=1):
            ws.cell(row=row_idx, column=col_idx, value=row.get(col_name, ""))

    # BUG: saves to current working directory with no unique name — concurrent jobs overwrite each other
    path = f"{report_id}.xlsx"
    wb.save(path)
    return path
