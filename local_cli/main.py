import sys
import time
from pathlib import Path

from auth_gmail import get_gmail_service
from composer import (
    append_links_to_body,
    ask_yes_no,
    collect_file_attachments,
    collect_link_attachments,
    collect_multiline_body,
    render_template,
)
from csv_validator import validate_csv
from gmail_sender import build_message, send_message
from reports import now_text, write_send_reports, write_validation_reports


def print_header():
    print("=" * 72)
    print("MULTI EMAIL GENERATOR - LOCAL CLI V3")
    print("Gmail API + OAuth | CSV Validation | Preview | Test Send | Reports")
    print("=" * 72)


def ask_required_text(label: str) -> str:
    while True:
        value = input(f"{label}: ").strip()
        if value:
            return value
        print(f"{label} cannot be empty.")


def show_validation_summary(valid_contacts, invalid_contacts, duplicate_contacts):
    print("\nCSV VALIDATION SUMMARY")
    print("-" * 72)
    print(f"Valid contacts     : {len(valid_contacts)}")
    print(f"Invalid contacts   : {len(invalid_contacts)}")
    print(f"Duplicate contacts : {len(duplicate_contacts)}")
    print("-" * 72)


def show_confirmation_preview(
    sender_email,
    valid_contacts,
    invalid_contacts,
    duplicate_contacts,
    subject,
    body_template,
    attachments,
    links,
):
    first_contact = valid_contacts[0]
    first_body = render_template(body_template, first_contact)
    first_body = append_links_to_body(first_body, links)

    print("\nFINAL CONFIRMATION PREVIEW")
    print("=" * 72)
    print(f"Sender email       : {sender_email}")
    print(f"Valid recipients   : {len(valid_contacts)}")
    print(f"Invalid contacts   : {len(invalid_contacts)}")
    print(f"Duplicate contacts : {len(duplicate_contacts)}")
    print(f"Subject            : {subject}")

    print("\nFirst personalized email preview:")
    print("-" * 72)
    print(first_body)
    print("-" * 72)

    print("\nFile attachments:")
    if attachments:
        for item in attachments:
            print(f"- {item.name}")
    else:
        print("- None")

    print("\nLink attachments:")
    if links:
        for link in links:
            print(f"- {link['label']}: {link['url']}")
    else:
        print("- None")

    print("=" * 72)


def send_test_email(service, sender_email, subject, body_template, attachments, links):
    print("\nTEST EMAIL SAFETY GATE")
    print("-" * 72)
    print("A test email is strongly recommended before bulk sending.")

    if not ask_yes_no("Send test email now?"):
        print("You skipped test email.")
        return ask_yes_no("Do you still want to allow bulk sending without test?")

    test_email = ask_required_text("Enter test recipient email")

    test_contact = {
        "id": "TEST",
        "name": "Test User",
        "phone number": "0000000000",
        "email": test_email,
    }

    test_body = render_template(body_template, test_contact)
    test_body = append_links_to_body(test_body, links)

    try:
        message = build_message(
            sender=sender_email,
            recipient=test_email,
            subject=f"[TEST] {subject}",
            body=test_body,
            attachments=attachments,
        )
        result = send_message(service, message)
        print(f"Test email sent successfully. Gmail message id: {result.get('id')}")
        return True
    except Exception as exc:
        print(f"Test email failed: {exc}")
        return False


def bulk_send_emails(
    service,
    sender_email,
    valid_contacts,
    invalid_contacts,
    duplicate_contacts,
    subject,
    body_template,
    attachments,
    links,
):
    sent_rows = []
    failed_rows = []
    skipped_rows = []

    for row in invalid_contacts:
        skipped_rows.append(
            {
                **row,
                "status": "skipped",
                "reason": row.get("validation_error", "Invalid contact"),
            }
        )

    for row in duplicate_contacts:
        skipped_rows.append(
            {
                **row,
                "status": "skipped",
                "reason": "Duplicate contact",
            }
        )

    print("\nBULK SENDING STARTED")
    print("-" * 72)

    for index, contact in enumerate(valid_contacts, start=1):
        recipient = contact["email"]

        try:
            personalized_body = render_template(body_template, contact)
            personalized_body = append_links_to_body(personalized_body, links)

            message = build_message(
                sender=sender_email,
                recipient=recipient,
                subject=subject,
                body=personalized_body,
                attachments=attachments,
            )

            result = send_message(service, message)

            sent_rows.append(
                {
                    **contact,
                    "status": "sent",
                    "gmail_message_id": result.get("id", ""),
                    "sent_at": now_text(),
                }
            )

            print(f"[{index}/{len(valid_contacts)}] Sent to {recipient}")

            time.sleep(1)

        except Exception as exc:
            failed_rows.append(
                {
                    **contact,
                    "status": "failed",
                    "error_message": str(exc),
                    "failed_at": now_text(),
                }
            )

            print(f"[{index}/{len(valid_contacts)}] Failed for {recipient}: {exc}")

    sent_path, failed_path, skipped_path = write_send_reports(
        sent_rows,
        failed_rows,
        skipped_rows,
    )

    print("\nBULK SEND COMPLETE")
    print("-" * 72)
    print(f"Sent   : {len(sent_rows)}")
    print(f"Failed : {len(failed_rows)}")
    print(f"Skipped: {len(skipped_rows)}")
    print("\nReports created:")
    print(f"- {sent_path}")
    print(f"- {failed_path}")
    print(f"- {skipped_path}")


def main():
    print_header()

    try:
        print("\nStep 1: Gmail OAuth Login")
        print("Browser login will open. Do not type Gmail password inside this app.")
        service = get_gmail_service()
        print("Gmail OAuth connected successfully.")

        sender_email = ask_required_text(
            "\nEnter the Gmail address you authenticated with"
        )

        print("\nStep 2: CSV Upload")
        csv_path = Path(ask_required_text("Enter CSV file path").strip('"'))

        valid_contacts, invalid_contacts, duplicate_contacts = validate_csv(csv_path)

        show_validation_summary(valid_contacts, invalid_contacts, duplicate_contacts)

        invalid_path, duplicate_path = write_validation_reports(
            invalid_contacts,
            duplicate_contacts,
        )

        print("\nValidation reports created:")
        print(f"- {invalid_path}")
        print(f"- {duplicate_path}")

        if not valid_contacts:
            print("\nNo valid contacts found. Bulk sending stopped.")
            sys.exit(1)

        print("\nStep 3: Email Composer")
        subject = ask_required_text("Enter email subject")
        body_template = collect_multiline_body()

        print("\nStep 4: Attachments")
        attachments = collect_file_attachments()
        links = collect_link_attachments()

        print("\nStep 5: Final Preview")
        show_confirmation_preview(
            sender_email=sender_email,
            valid_contacts=valid_contacts,
            invalid_contacts=invalid_contacts,
            duplicate_contacts=duplicate_contacts,
            subject=subject,
            body_template=body_template,
            attachments=attachments,
            links=links,
        )

        print("\nStep 6: Test Send")
        test_allowed = send_test_email(
            service=service,
            sender_email=sender_email,
            subject=subject,
            body_template=body_template,
            attachments=attachments,
            links=links,
        )

        if not test_allowed:
            print("Bulk sending blocked because test email was not successful.")
            sys.exit(1)

        print("\nStep 7: Final Bulk Confirmation")
        if not ask_yes_no("Send all emails to valid contacts?"):
            print("Bulk sending cancelled by user.")
            sys.exit(0)

        bulk_send_emails(
            service=service,
            sender_email=sender_email,
            valid_contacts=valid_contacts,
            invalid_contacts=invalid_contacts,
            duplicate_contacts=duplicate_contacts,
            subject=subject,
            body_template=body_template,
            attachments=attachments,
            links=links,
        )

    except KeyboardInterrupt:
        print("\nProcess cancelled by user.")
        sys.exit(1)

    except Exception as exc:
        print(f"\nERROR: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()