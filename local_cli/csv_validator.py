import csv
from pathlib import Path
from typing import Dict, List, Tuple

from email_validator import validate_email, EmailNotValidError


REQUIRED_HEADERS = ["id", "name", "phone number", "email"]


def normalize_row(row: Dict[str, str]) -> Dict[str, str]:
    return {
        "id": (row.get("id") or "").strip(),
        "name": (row.get("name") or "").strip(),
        "phone number": (row.get("phone number") or "").strip(),
        "email": (row.get("email") or "").strip().lower(),
    }


def is_valid_email(email: str) -> Tuple[bool, str]:
    try:
        validate_email(email, check_deliverability=False)
        return True, ""
    except EmailNotValidError as exc:
        return False, str(exc)


def validate_csv(csv_path: Path):
    """
    Reads a CSV and splits rows into:
    - valid contacts
    - invalid contacts
    - duplicate contacts
    """

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    if csv_path.suffix.lower() != ".csv":
        raise ValueError("Only .csv files are allowed.")

    valid_contacts: List[Dict[str, str]] = []
    invalid_contacts: List[Dict[str, str]] = []
    duplicate_contacts: List[Dict[str, str]] = []

    seen_emails = set()

    with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no headers.")

        headers = [header.strip().lower() for header in reader.fieldnames]

        missing_headers = [h for h in REQUIRED_HEADERS if h not in headers]
        if missing_headers:
            raise ValueError(
                f"Missing required headers: {', '.join(missing_headers)}. "
                f"Required headers are: {', '.join(REQUIRED_HEADERS)}"
            )

        for row_number, row in enumerate(reader, start=2):
            clean = normalize_row(row)
            clean["source_row"] = str(row_number)
            errors = []

            if not clean["id"]:
                errors.append("Missing id")

            if not clean["name"]:
                errors.append("Missing name")

            if not clean["email"]:
                errors.append("Missing email")
            else:
                email_ok, email_error = is_valid_email(clean["email"])
                if not email_ok:
                    errors.append(f"Invalid email: {email_error}")

            if not clean["phone number"]:
                errors.append("Missing phone number")

            if errors:
                clean["validation_error"] = "; ".join(errors)
                invalid_contacts.append(clean)
                continue

            if clean["email"] in seen_emails:
                clean["validation_error"] = "Duplicate email"
                duplicate_contacts.append(clean)
                continue

            seen_emails.add(clean["email"])
            valid_contacts.append(clean)

    return valid_contacts, invalid_contacts, duplicate_contacts