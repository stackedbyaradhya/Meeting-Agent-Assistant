from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.insights_agent import run_insights_agent
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import ActionItem, Meeting, User
from app.schemas.schemas import DashboardSummaryOut

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummaryOut)
def dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    total_meetings = db.scalar(select(func.count(Meeting.id)).where(Meeting.organizer_id == current_user.id)) or 0
    avg_duration = db.scalar(select(func.avg(Meeting.duration_minutes)).where(Meeting.organizer_id == current_user.id)) or 0
    overdue_actions = (
        db.scalar(
            select(func.count(ActionItem.id)).join(Meeting, Meeting.id == ActionItem.meeting_id).where(
                Meeting.organizer_id == current_user.id, ActionItem.completed.is_(False)
            )
        )
        or 0
    )
    score = max(0, min(100, float(100 - overdue_actions * 5)))
    return DashboardSummaryOut(
        total_meetings=int(total_meetings),
        avg_duration=float(avg_duration),
        overdue_actions=int(overdue_actions),
        meeting_efficiency_score=float(score),
    )


@router.get("/insights")
async def dashboard_insights(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _ = db
    summary = dashboard_summary(current_user=current_user, db=db)
    insight = await run_insights_agent(summary.model_dump())
    return {"summary": summary, "insights": insight}
