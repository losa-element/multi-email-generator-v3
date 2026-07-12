import base64
import mimetypes
from email.message import EmailMessage
from pathlib import Path
from typing import List, Optional


def build_message(
    sender: str,
    recipient: str,
    subject: str,
    body: str,
    attachments: Optional[List[Path]] = None,
):
    """
    Builds a Gmail API compatible email message.

    Gmail API requires:
    - MIME message
    - Base64URL encoding
    """

    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    for attachment_path in attachments or []:
        content_type, _ = mimetypes.guess_type(str(attachment_path))

        if content_type is None:
            maintype, subtype = "application", "octet-stream"
        else:
            maintype, subtype = content_type.split("/", 1)

        file_data = attachment_path.read_bytes()

        message.add_attachment(
            file_data,
            maintype=maintype,
            subtype=subtype,
            filename=attachment_path.name,
        )

    encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    return {"raw": encoded_message}


def send_message(service, message):
    return service.users().messages().send(userId="me", body=message).execute()