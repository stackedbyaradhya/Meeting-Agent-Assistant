import asyncio

try:
    from celery import Celery
except ImportError:  # pragma: no cover - local fallback when celery isn't installed
    Celery = None  # type: ignore[assignment]

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.integration_service import deliver_followup

if Celery:
    celery_app = Celery("meeting_assistant", broker=settings.redis_url, backend=settings.redis_url)
    celery_app.conf.task_serializer = "json"
    celery_app.conf.result_serializer = "json"
    celery_app.conf.accept_content = ["json"]
    celery_app.conf.task_time_limit = 60
else:
    celery_app = None


def _send_followup_impl(
    self,
    user_id: str,
    channel: str,
    recipients: list[str],
    subject: str,
    body: str,
) -> dict:
    session = SessionLocal()
    try:
        result = asyncio.run(
            deliver_followup(
                db=session,
                user_id=user_id,
                channel=channel,
                recipients=recipients,
                subject=subject,
                body=body,
            )
        )
        session.commit()
        return {"status": "sent", "provider_result": result}
    finally:
        session.close()


if celery_app:
    send_async_followup = celery_app.task(  # type: ignore[assignment]
        bind=True, autoretry_for=(Exception,), retry_backoff=2, max_retries=3
    )(_send_followup_impl)
else:
    class _LocalTask:
        def delay(self, **kwargs):
            class _Result:
                id = "local-dev-task"

            _send_followup_impl(None, **kwargs)
            return _Result()

    send_async_followup = _LocalTask()
