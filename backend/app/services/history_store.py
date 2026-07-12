from datetime import datetime
from typing import Dict, List, Optional


JOBS: Dict[str, dict] = {}


def save_job(
    job_id: str,
    filename: str,
    valid_contacts: List[dict],
    invalid_contacts: List[dict],
    duplicate_contacts: List[dict],
):
    JOBS[job_id] = {
        "job_id": job_id,
        "filename": filename,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "status": "uploaded",
        "valid_contacts": valid_contacts,
        "invalid_contacts": invalid_contacts,
        "duplicate_contacts": duplicate_contacts,
        "valid_count": len(valid_contacts),
        "invalid_count": len(invalid_contacts),
        "duplicate_count": len(duplicate_contacts),
        "subject": None,
        "body_template": None,
        "links": [],
        "composed_at": None,
        "test_sent": False,
        "test_sent_at": None,
        "bulk_sent": False,
        "bulk_sent_at": None,
        "sent_report": [],
        "failed_report": [],
        "skipped_report": [],
    }

    return JOBS[job_id]


def get_job(job_id: str) -> Optional[dict]:
    return JOBS.get(job_id)


def list_jobs():
    return [
        {
            "job_id": job["job_id"],
            "filename": job["filename"],
            "created_at": job["created_at"],
            "status": job["status"],
            "valid_count": job["valid_count"],
            "invalid_count": job["invalid_count"],
            "duplicate_count": job["duplicate_count"],
            "subject": job.get("subject"),
            "test_sent": job.get("test_sent", False),
            "bulk_sent": job.get("bulk_sent", False),
        }
        for job in JOBS.values()
    ]


def delete_job(job_id: str) -> bool:
    if job_id in JOBS:
        del JOBS[job_id]
        return True

    return False


def save_compose_data(
    job_id: str,
    subject: str,
    body_template: str,
    links: List[dict],
):
    job = get_job(job_id)

    if not job:
        return None

    job["subject"] = subject
    job["body_template"] = body_template
    job["links"] = links
    job["status"] = "composed"
    job["composed_at"] = datetime.now().isoformat(timespec="seconds")

    return job


def mark_test_sent(job_id: str):
    job = get_job(job_id)

    if not job:
        return None

    job["test_sent"] = True
    job["test_sent_at"] = datetime.now().isoformat(timespec="seconds")
    job["status"] = "test_sent"

    return job


def save_bulk_reports(
    job_id: str,
    sent_report: List[dict],
    failed_report: List[dict],
    skipped_report: List[dict],
):
    job = get_job(job_id)

    if not job:
        return None

    job["sent_report"] = sent_report
    job["failed_report"] = failed_report
    job["skipped_report"] = skipped_report
    job["bulk_sent"] = True
    job["bulk_sent_at"] = datetime.now().isoformat(timespec="seconds")
    job["status"] = "bulk_completed"

    return job