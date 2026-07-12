from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, HttpUrl


class LinkAttachment(BaseModel):
    label: str = Field(..., min_length=1, max_length=100)
    url: HttpUrl


class ComposeRequest(BaseModel):
    subject: str = Field(..., min_length=1, max_length=200)
    body_template: str = Field(..., min_length=1)
    links: Optional[List[LinkAttachment]] = []


class TestSendRequest(BaseModel):
    sender_email: EmailStr
    test_recipient_email: EmailStr


class BulkSendRequest(BaseModel):
    sender_email: EmailStr
    confirm_send: bool = Field(
        ...,
        description="Must be true to allow bulk sending.",
    )