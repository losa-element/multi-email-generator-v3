from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def get_gmail_service():
    """
    Creates an authenticated Gmail API service using Google OAuth.

    Rules:
    - No Gmail password
    - No app password
    - Browser OAuth only
    - token.json is created locally after login
    """

    base_dir = Path(__file__).resolve().parent
    credentials_path = base_dir / "credentials.json"
    token_path = base_dir / "token.json"

    if not credentials_path.exists():
        raise FileNotFoundError(
            "credentials.json not found inside local_cli/. "
            "Download it from Google Cloud OAuth Desktop Client and place it here."
        )

    creds = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(credentials_path),
                SCOPES,
            )
            creds = flow.run_local_server(port=0)

        token_path.write_text(creds.to_json(), encoding="utf-8")

    return build("gmail", "v1", credentials=creds)