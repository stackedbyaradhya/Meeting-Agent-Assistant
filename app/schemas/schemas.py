from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class AuthRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["admin", "manager", "member"] = "member"


class AuthLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str


class MeetingScheduleRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    request_text: str = Field(min_length=5, max_length=1000)
    scheduled_at: datetime
    duration_minutes: int = Field(default=30, ge=15, le=240)
    timezone: str = Field(default="UTC", min_length=2, max_length=64)
    participants: list[EmailStr] = Field(min_length=1, max_length=30)

    @field_validator("scheduled_at")
    @classmethod
    def ensure_future_date(cls, value: datetime) -> datetime:
        if value <= datetime.utcnow():
            raise ValueError("scheduled_at must be in the future")
        return value


class MeetingOut(BaseModel):
    id: str
    title: str
    organizer_id: str
    scheduled_at: datetime
    duration_minutes: int
    timezone: str
    status: str
    meeting_link: str


class AgendaGenerateRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=255)


class AgendaItemOut(BaseModel):
    id: str
    topic: str
    owner: str
    duration_minutes: int
    order: int


class SummarizeRequest(BaseModel):
    transcript_text: str = Field(min_length=30, max_length=50000)


class SummaryOut(BaseModel):
    summary: str
    decisions: str
    blockers: str


class ActionItemOut(BaseModel):
    id: str
    task: str
    owner_email: EmailStr
    due_date: datetime | None
    priority: str
    completed: bool


class ActionCompletePayload(BaseModel):
    completed: bool = True


class ActionReassignPayload(BaseModel):
    owner_email: EmailStr


class FollowupRequest(BaseModel):
    channel: Literal["email", "slack"] = "email"


class DashboardSummaryOut(BaseModel):
    total_meetings: int
    avg_duration: float
    overdue_actions: int
    meeting_efficiency_score: float


class IntegrationConnectPayload(BaseModel):
    provider: Literal["google", "gmail", "slack"]
    token: str = Field(min_length=10, max_length=4096)


class IntegrationOut(BaseModel):
    id: str
    provider: str
    created_at: datetime
