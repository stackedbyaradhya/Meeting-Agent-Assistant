from celery import Celery

from app.core.config import settings

celery_app = Celery("meeting_assistant", broker=settings.redis_url, backend=settings.redis_url)

@celery_app.task
def send_async_followup(message: str) -> str:
    return f"queued:{message[:40]}"
