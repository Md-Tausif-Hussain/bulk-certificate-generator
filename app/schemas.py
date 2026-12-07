from datetime import date
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from app.config import MAX_RECIPIENTS


class RecipientInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Recipient name cannot be blank")
        return value


class JobCreate(BaseModel):
    event_name: str = Field(min_length=1, max_length=200)
    issuer: str = Field(min_length=1, max_length=150)
    issue_date: date = Field(default_factory=date.today)
    recipients: list[dict] = Field(min_length=1, max_length=MAX_RECIPIENTS)

    @field_validator("event_name", "issuer")
    @classmethod
    def required_text_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value


class CertificateResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    recipient_name: str
    recipient_email: str
    status: str
    error: str | None = None


class JobResult(BaseModel):
    id: int
    event_name: str
    issuer: str
    issue_date: date
    status: str
    total: int
    succeeded: int
    failed: int
    pending: int
    certificates: list[CertificateResult]
