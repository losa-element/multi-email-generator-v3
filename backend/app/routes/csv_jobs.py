import csv
import io
import time
from datetime import datetime

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.models.schemas import BulkSendRequest, ComposeRequest, TestSendRequest
from app.services.composer_service import build_first_email_preview
from app.services.csv_service import validate_csv_content
from app.services.gmail_service import build_message, get_gmail_service, send_gmail_message
from app.services.history_store import (
    delete_job,
    get_job,
    list_jobs,
    mark_test_sent,
    save_bulk_reports,
    save_compose_data,
    save_job,
)


router = APIRouter(prefix="/api/jobs", tags=["CSV Jobs"])


def now_text():
    return datetime.now().isoformat(timespec="seconds")


@router.post("/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded.")

    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed.")

    try:
        content = await file.read()
        result = validate_csv_content(content)

        job = save_job(
            job_id=result["job_id"],
            filename=file.filename,
            valid_contacts=result["valid_contacts"],
            invalid_contacts=result["invalid_contacts"],
            duplicate_contacts=result["duplicate_contacts"],
        )

        return {
            "job_id": job["job_id"],
            "filename": job["filename"],
            "valid_count": job["valid_count"],
            "invalid_count": job["invalid_count"],
            "duplicate_count": job["duplicate_count"],
            "valid_preview": job["valid_contacts"][:5],
            "invalid_preview": job["invalid_contacts"][:5],
            "duplicate_preview": job["duplicate_contacts"][:5],
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV must be encoded as UTF-8.")

    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unexpected server error: {str(exc)}")


@router.get("/{job_id}/preview")
def preview_job(job_id: str):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    return {
        "job_id": job["job_id"],
        "filename": job["filename"],
        "status": job["status"],
        "valid_contacts": job["valid_contacts"],
        "invalid_contacts": job["invalid_contacts"],
        "duplicate_contacts": job["duplicate_contacts"],
        "valid_count": job["valid_count"],
        "invalid_count": job["invalid_count"],
        "duplicate_count": job["duplicate_count"],
        "subject": job.get("subject"),
        "body_template": job.get("body_template"),
        "links": job.get("links", []),
        "test_sent": job.get("test_sent", False),
        "bulk_sent": job.get("bulk_sent", False),
        "sent_report": job.get("sent_report", []),
        "failed_report": job.get("failed_report", []),
        "skipped_report": job.get("skipped_report", []),
    }


@router.post("/{job_id}/compose")
def compose_email(job_id: str, payload: ComposeRequest):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    if job["valid_count"] == 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot compose email because there are no valid contacts.",
        )

    links = [
        {
            "label": link.label,
            "url": str(link.url),
        }
        for link in payload.links
    ]

    updated_job = save_compose_data(
        job_id=job_id,
        subject=payload.subject,
        body_template=payload.body_template,
        links=links,
    )

    first_email_preview = build_first_email_preview(
        body_template=payload.body_template,
        contact=updated_job["valid_contacts"][0],
        links=links,
    )

    return {
        "job_id": updated_job["job_id"],
        "status": updated_job["status"],
        "subject": updated_job["subject"],
        "body_template": updated_job["body_template"],
        "links": updated_job["links"],
        "first_email_preview": first_email_preview,
    }


@router.post("/{job_id}/send-test")
def send_test_email(job_id: str, payload: TestSendRequest):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    if not job.get("subject") or not job.get("body_template"):
        raise HTTPException(
            status_code=400,
            detail="Compose email before sending a test email.",
        )

    if job["valid_count"] == 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot send test because there are no valid contacts.",
        )

    try:
        test_contact = {
            "id": "TEST",
            "name": "Test User",
            "phone number": "0000000000",
            "email": str(payload.test_recipient_email),
        }

        test_body = build_first_email_preview(
            body_template=job["body_template"],
            contact=test_contact,
            links=job.get("links", []),
        )

        service = get_gmail_service()

        message = build_message(
            sender=str(payload.sender_email),
            recipient=str(payload.test_recipient_email),
            subject=f"[TEST] {job['subject']}",
            body=test_body,
            attachments=[],
        )

        result = send_gmail_message(service, message)
        mark_test_sent(job_id)

        return {
            "job_id": job_id,
            "status": "test_sent",
            "gmail_message_id": result.get("id"),
            "test_recipient_email": str(payload.test_recipient_email),
        }

    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Test email failed: {str(exc)}",
        )


@router.post("/{job_id}/send-bulk")
def send_bulk_email(job_id: str, payload: BulkSendRequest):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    if not payload.confirm_send:
        raise HTTPException(
            status_code=400,
            detail="Bulk send blocked. confirm_send must be true.",
        )

    if not job.get("subject") or not job.get("body_template"):
        raise HTTPException(
            status_code=400,
            detail="Compose email before bulk sending.",
        )

    if not job.get("test_sent"):
        raise HTTPException(
            status_code=400,
            detail="Send a test email successfully before bulk sending.",
        )

    if job["valid_count"] == 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot bulk send because there are no valid contacts.",
        )

    sent_report = []
    failed_report = []
    skipped_report = []

    for row in job["invalid_contacts"]:
        skipped_report.append(
            {
                **row,
                "status": "skipped",
                "reason": row.get("validation_error", "Invalid contact"),
            }
        )

    for row in job["duplicate_contacts"]:
        skipped_report.append(
            {
                **row,
                "status": "skipped",
                "reason": "Duplicate contact",
            }
        )

    try:
        service = get_gmail_service()

        for index, contact in enumerate(job["valid_contacts"], start=1):
            try:
                personalized_body = build_first_email_preview(
                    body_template=job["body_template"],
                    contact=contact,
                    links=job.get("links", []),
                )

                message = build_message(
                    sender=str(payload.sender_email),
                    recipient=contact["email"],
                    subject=job["subject"],
                    body=personalized_body,
                    attachments=[],
                )

                result = send_gmail_message(service, message)

                sent_report.append(
                    {
                        "id": contact.get("id"),
                        "name": contact.get("name"),
                        "phone number": contact.get("phone number"),
                        "email": contact.get("email"),
                        "status": "sent",
                        "gmail_message_id": result.get("id"),
                        "sent_at": now_text(),
                    }
                )

                time.sleep(1)

            except Exception as exc:
                failed_report.append(
                    {
                        "id": contact.get("id"),
                        "name": contact.get("name"),
                        "phone number": contact.get("phone number"),
                        "email": contact.get("email"),
                        "status": "failed",
                        "error_message": str(exc),
                        "failed_at": now_text(),
                    }
                )

        updated_job = save_bulk_reports(
            job_id=job_id,
            sent_report=sent_report,
            failed_report=failed_report,
            skipped_report=skipped_report,
        )

        return {
            "job_id": job_id,
            "status": updated_job["status"],
            "sent_count": len(sent_report),
            "failed_count": len(failed_report),
            "skipped_count": len(skipped_report),
            "sent_report": sent_report,
            "failed_report": failed_report,
            "skipped_report": skipped_report,
        }

    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Bulk send failed: {str(exc)}",
        )


@router.get("/{job_id}/report.csv")
def download_report_csv(job_id: str):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    sent_report = job.get("sent_report", [])
    failed_report = job.get("failed_report", [])
    skipped_report = job.get("skipped_report", [])

    if not sent_report and not failed_report and not skipped_report:
        raise HTTPException(
            status_code=400,
            detail="No report available. Run bulk send first.",
        )

    output = io.StringIO()

    fieldnames = [
        "report_type",
        "id",
        "name",
        "phone number",
        "email",
        "status",
        "gmail_message_id",
        "error_message",
        "reason",
        "sent_at",
        "failed_at",
    ]

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for row in sent_report:
        writer.writerow(
            {
                "report_type": "sent",
                "id": row.get("id", ""),
                "name": row.get("name", ""),
                "phone number": row.get("phone number", ""),
                "email": row.get("email", ""),
                "status": row.get("status", ""),
                "gmail_message_id": row.get("gmail_message_id", ""),
                "error_message": "",
                "reason": "",
                "sent_at": row.get("sent_at", ""),
                "failed_at": "",
            }
        )

    for row in failed_report:
        writer.writerow(
            {
                "report_type": "failed",
                "id": row.get("id", ""),
                "name": row.get("name", ""),
                "phone number": row.get("phone number", ""),
                "email": row.get("email", ""),
                "status": row.get("status", ""),
                "gmail_message_id": "",
                "error_message": row.get("error_message", ""),
                "reason": "",
                "sent_at": "",
                "failed_at": row.get("failed_at", ""),
            }
        )

    for row in skipped_report:
        writer.writerow(
            {
                "report_type": "skipped",
                "id": row.get("id", ""),
                "name": row.get("name", ""),
                "phone number": row.get("phone number", ""),
                "email": row.get("email", ""),
                "status": row.get("status", ""),
                "gmail_message_id": "",
                "error_message": "",
                "reason": row.get("reason", ""),
                "sent_at": "",
                "failed_at": "",
            }
        )

    output.seek(0)

    filename = f"email_report_{job_id}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        },
    )


@router.get("")
def get_all_jobs():
    return {
        "jobs": list_jobs()
    }


@router.delete("/{job_id}")
def remove_job(job_id: str):
    deleted = delete_job(job_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found.")

    return {
        "deleted": True,
        "job_id": job_id,
    }