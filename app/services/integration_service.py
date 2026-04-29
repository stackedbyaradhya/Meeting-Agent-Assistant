from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.gmail import send_email
from app.integrations.google_calendar import create_google_event
from app.integrations.slack import send_slack_message
from app.models.models import IntegrationToken
from app.utils.token_crypto import token_crypto


def _get_provider_token(db: Session, user_id: str, provider: str) -> str | None:
    row = db.scalar(
        select(IntegrationToken).where(
            IntegrationToken.user_id == user_id,
            IntegrationToken.provider == provider,
        )
    )
    if not row:
        return None
    return token_crypto.decrypt(row.encrypted_token)


async def maybe_create_calendar_event(
    db: Session,
    user_id: str,
    meeting_title: str,
    start_at: datetime,
    duration_minutes: int,
    timezone: str,
    attendees: list[str],
) -> str:
    token = _get_provider_token(db, user_id, "google")
    if not token:
        return ""
    payload = {
        "summary": meeting_title,
        "start": {"dateTime": start_at.isoformat(), "timeZone": timezone},
        "end": {
            "dateTime": (start_at + timedelta(minutes=duration_minutes)).isoformat(),
            "timeZone": timezone,
        },
        "attendees": [{"email": email} for email in attendees],
        "conferenceData": {"createRequest": {"requestId": f"{user_id}-{int(start_at.timestamp())}"}},
    }
    result = await create_google_event(token, payload)
    return result.get("link", "")


async def deliver_followup(
    db: Session,
    user_id: str,
    channel: str,
    recipients: list[str],
    subject: str,
    body: str,
) -> dict:
    if channel == "slack":
        slack_token = _get_provider_token(db, user_id, "slack") or settings.slack_bot_token
        if not slack_token:
            raise ValueError("No Slack integration token configured")
        channel_id = recipients[0] if recipients else "#general"
        return await send_slack_message(slack_token, channel_id, body)

    gmail_token = _get_provider_token(db, user_id, "gmail")
    if not gmail_token:
        raise ValueError("No Gmail integration token configured")
    to_email = recipients[0] if recipients else ""
    return await send_email(gmail_token, to_email, subject, body)
