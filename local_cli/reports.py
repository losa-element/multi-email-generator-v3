import csv
from datetime import datetime
from pathlib import Path


REPORT_DIR = Path(__file__).resolve().parent / "reports"


def ensure_report_dir():
    REPORT_DIR.mkdir(exist_ok=True)


def write_report(filename: str, rows: list, fieldnames: list):
    ensure_report_dir()

    path = REPORT_DIR / filename

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for row in rows:
            safe_row = {field: row.get(field, "") for field in fieldnames}
            writer.writerow(safe_row)

    return path


def write_validation_reports(invalid_contacts: list, duplicate_contacts: list):
    common_fields = [
        "source_row",
        "id",
        "name",
        "phone number",
        "email",
        "validation_error",
    ]

    invalid_path = write_report(
        "invalid_contacts.csv",
        invalid_contacts,
        common_fields,
    )

    duplicate_path = write_report(
        "duplicate_contacts.csv",
        duplicate_contacts,
        common_fields,
    )

    return invalid_path, duplicate_path


def write_send_reports(sent_rows: list, failed_rows: list, skipped_rows: list):
    sent_fields = [
        "id",
        "name",
        "phone number",
        "email",
        "status",
        "gmail_message_id",
        "sent_at",
    ]

    failed_fields = [
        "id",
        "name",
        "phone number",
        "email",
        "status",
        "error_message",
        "failed_at",
    ]

    skipped_fields = [
        "source_row",
        "id",
        "name",
        "phone number",
        "email",
        "status",
        "reason",
    ]

    sent_path = write_report("sent_report.csv", sent_rows, sent_fields)
    failed_path = write_report("failed_report.csv", failed_rows, failed_fields)
    skipped_path = write_report("skipped_report.csv", skipped_rows, skipped_fields)

    return sent_path, failed_path, skipped_path


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")