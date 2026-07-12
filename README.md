# Multi Email Generator V3

A professional full-stack bulk email generator built with Python, FastAPI, React, Gmail API OAuth, and CSV validation.

---

## Project Goal

The goal of this project is to build a secure and professional email generator that can:

- Upload a CSV contact file
- Validate recipient data
- Separate valid, invalid, and duplicate contacts
- Compose personalized emails
- Send a test email first
- Send bulk emails only after confirmation
- Download final reports

This project does **not** use Gmail app passwords or SMTP password-based sending. It uses Gmail API OAuth.

---

## Technology Stack

### Local CLI

- Python
- Gmail API
- Google OAuth
- CSV validation

### Backend

- FastAPI
- Uvicorn
- Pydantic
- Gmail API
- In-memory job history for development

### Frontend

- React
- Vite
- Axios
- Lucide React icons
- CSS dashboard styling

---

## Main Features

- Gmail API OAuth-based email sending
- CSV upload and validation
- Required CSV headers:
  - `id`
  - `name`
  - `phone number`
  - `email`
- Invalid email detection
- Duplicate email detection
- Missing field detection
- Email subject and body composer
- Personalization variables:
  - `{name}`
  - `{email}`
  - `{phone}`
- Link attachment support
- Test email safety gate
- Final bulk confirmation
- Bulk email sending to valid contacts only
- Invalid and duplicate contacts are skipped
- Sent, failed, and skipped report generation
- CSV report download
- React frontend dashboard
- FastAPI Swagger API documentation

---

## Folder Structure

```text
multi-email-generator/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── routes/
│   │   │   └── csv_jobs.py
│   │   ├── services/
│   │   │   ├── csv_service.py
│   │   │   ├── composer_service.py
│   │   │   ├── gmail_service.py
│   │   │   └── history_store.py
│   │   └── models/
│   │       └── schemas.py
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── App.css
│   ├── package.json
│   └── .env.example
│
├── local_cli/
│   ├── main.py
│   ├── auth_gmail.py
│   ├── gmail_sender.py
│   ├── csv_validator.py
│   ├── composer.py
│   ├── reports.py
│   ├── requirements.txt
│   └── .env.example
│
├── sample_data/
│   ├── contacts_valid.csv
│   ├── contacts_invalid_duplicates.csv
│   └── contacts_safe_bulk_test.csv
│
├── docs/
│   └── screenshots/
│
├── README.md
└── .gitignore