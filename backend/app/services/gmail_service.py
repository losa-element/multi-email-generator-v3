import base64
import mimetypes
from email.message import EmailMessage
from pathlib import Path
from typing import List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


BASE_DIR = Path(__file__).resolve().parents[2]
TOKEN_PATH = BASE_DIR / "token.json"
CREDENTIALS_PATH = BASE_DIR / "credentials.json"


def get_gmail_service():
    if not TOKEN_PATH.exists():
        raise FileNotFoundError(
            "token.json not found in backend folder. "
            "For local testing, copy token.json from local_cli to backend."
        )

    if not CREDENTIALS_PATH.exists():
        raise FileNotFoundError(
            "credentials.json not found in backend folder. "
            "For local testing, copy credentials.json from local_cli to backend."
        )

    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
        else:
            raise RuntimeError("Gmail token is invalid. Reconnect Gmail OAuth.")

    return build("gmail", "v1", credentials=creds)


def build_message(
    sender: str,
    recipient: str,
    subject: str,
    body: str,
    attachments: Optional[List[Path]] = None,
):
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

        message.add_attachment(
            attachment_path.read_bytes(),
            maintype=maintype,
            subtype=subtype,
            filename=attachment_path.name,
        )

    encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    return {"raw": encoded_message}


def send_gmail_message(service, message):
    return service.users().messages().send(userId="me", body=message).execute()