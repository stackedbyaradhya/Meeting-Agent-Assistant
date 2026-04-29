from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.action_agent import run_action_agent
from app.agents.agenda_agent import run_agenda_agent
from app.agents.followup_agent import run_followup_agent
from app.agents.scheduler_agent import run_scheduler_agent
from app.agents.summary_agent import run_summary_agent
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import (
    ActionItem,
    AgendaItem,
    FollowupLog,
    Meeting,
    MeetingParticipant,
    MeetingStatus,
    MeetingSummary,
    MeetingTranscript,
    User,
)
from app.schemas.schemas import (
    ActionCompletePayload,
    ActionItemOut,
    ActionReassignPayload,
    AgendaGenerateRequest,
    AgendaItemOut,
    FollowupRequest,
    MeetingOut,
    MeetingScheduleRequest,
    SummarizeRequest,
    SummaryOut,
)
from app.services.celery_app import send_async_followup
from app.services.integration_service import deliver_followup, maybe_create_calendar_event
from app.utils.transcript_parser import parse_transcript_file

router = APIRouter(prefix="/meetings", tags=["meetings"])


@router.post("/schedule", response_model=MeetingOut, status_code=201)
async def schedule_meeting(
    payload: MeetingScheduleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    await run_scheduler_agent(payload.request_text, [str(p) for p in payload.participants], payload.timezone)
    meeting = Meeting(
        title=payload.title,
        organizer_id=current_user.id,
        scheduled_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        timezone=payload.timezone,
        meeting_link="",
    )
    db.add(meeting)
    db.flush()
    for email in payload.participants:
        db.add(MeetingParticipant(meeting_id=meeting.id, email=str(email), timezone=payload.timezone))
    meeting.meeting_link = await maybe_create_calendar_event(
        db=db,
        user_id=current_user.id,
        meeting_title=payload.title,
        start_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        timezone=payload.timezone,
        attendees=[str(email) for email in payload.participants],
    ) or f"https://meet.google.com/{datetime.utcnow().strftime('%H%M%S')}"
    db.commit()
    db.refresh(meeting)
    return MeetingOut.model_validate(meeting, from_attributes=True)


@router.get("", response_model=list[MeetingOut])
def list_meetings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meetings = db.scalars(select(Meeting).where(Meeting.organizer_id == current_user.id).order_by(Meeting.scheduled_at.desc())).all()
    return [MeetingOut.model_validate(m, from_attributes=True) for m in meetings]


@router.get("/{meeting_id}", response_model=MeetingOut)
def get_meeting(meeting_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if meeting.organizer_id != current_user.id and current_user.role == "member":
        raise HTTPException(status_code=403, detail="Not authorized")
    return MeetingOut.model_validate(meeting, from_attributes=True)


@router.patch("/{meeting_id}/cancel", response_model=MeetingOut)
def cancel_meeting(meeting_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if meeting.organizer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only organizer can cancel")
    meeting.status = MeetingStatus.CANCELLED
    db.commit()
    db.refresh(meeting)
    return MeetingOut.model_validate(meeting, from_attributes=True)


@router.post("/{meeting_id}/generate-agenda", response_model=list[AgendaItemOut])
async def generate_agenda(meeting_id: str, payload: AgendaGenerateRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    ai_agenda = await run_agenda_agent(payload.topic)
    items = ai_agenda.get("agenda_items", [])
    db.query(AgendaItem).filter(AgendaItem.meeting_id == meeting_id).delete()
    for i, item in enumerate(items, start=1):
        db.add(
            AgendaItem(
                meeting_id=meeting_id,
                order=i,
                topic=item.get("topic", f"Agenda point {i}"),
                owner=item.get("owner", current_user.full_name),
                duration_minutes=int(item.get("duration_minutes", 5)),
            )
        )
    db.commit()
    saved = db.scalars(select(AgendaItem).where(AgendaItem.meeting_id == meeting_id).order_by(AgendaItem.order)).all()
    return [AgendaItemOut.model_validate(x, from_attributes=True) for x in saved]


@router.get("/{meeting_id}/agenda", response_model=list[AgendaItemOut])
def get_agenda(meeting_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _ = current_user
    saved = db.scalars(select(AgendaItem).where(AgendaItem.meeting_id == meeting_id).order_by(AgendaItem.order)).all()
    return [AgendaItemOut.model_validate(x, from_attributes=True) for x in saved]


@router.post("/{meeting_id}/summarize", response_model=SummaryOut)
async def summarize_meeting(
    meeting_id: str,
    payload: SummarizeRequest | None = None,
    transcript_file: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ = current_user
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    transcript = payload.transcript_text if payload else ""
    if transcript_file:
        raw_content = await transcript_file.read()
        transcript = parse_transcript_file(
            file_name=transcript_file.filename or "transcript.txt",
            content=raw_content,
            content_type=transcript_file.content_type,
        )
    if len(transcript) < 30:
        raise HTTPException(status_code=422, detail="Transcript is too short")
    db.add(MeetingTranscript(meeting_id=meeting_id, content=transcript))
    summary_payload = await run_summary_agent(transcript)
    summary = MeetingSummary(
        meeting_id=meeting_id,
        summary=summary_payload.get("summary", ""),
        decisions=summary_payload.get("decisions", ""),
        blockers=summary_payload.get("blockers", ""),
    )
    db.add(summary)
    actions = await run_action_agent(summary_payload.get("actions", []))
    for action in actions:
        db.add(
            ActionItem(
                meeting_id=meeting_id,
                task=action.get("task", "Follow up on pending item"),
                owner_email=action.get("owner_email", "owner@example.com"),
                priority=action.get("priority", "medium"),
            )
        )
    db.commit()
    return SummaryOut(summary=summary.summary, decisions=summary.decisions, blockers=summary.blockers)


@router.get("/{meeting_id}/actions", response_model=list[ActionItemOut])
def get_actions(meeting_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _ = current_user
    actions = db.scalars(select(ActionItem).where(ActionItem.meeting_id == meeting_id).order_by(ActionItem.created_at.desc())).all()
    return [ActionItemOut.model_validate(a, from_attributes=True) for a in actions]


@router.patch("/actions/{action_id}/complete", response_model=ActionItemOut)
def complete_action(action_id: str, payload: ActionCompletePayload, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _ = current_user
    action = db.get(ActionItem, action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Action item not found")
    action.completed = payload.completed
    db.commit()
    db.refresh(action)
    return ActionItemOut.model_validate(action, from_attributes=True)


@router.patch("/actions/{action_id}/reassign", response_model=ActionItemOut)
def reassign_action(action_id: str, payload: ActionReassignPayload, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _ = current_user
    action = db.get(ActionItem, action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Action item not found")
    action.owner_email = str(payload.owner_email)
    db.commit()
    db.refresh(action)
    return ActionItemOut.model_validate(action, from_attributes=True)


@router.post("/{meeting_id}/send-followup")
async def send_followup(meeting_id: str, payload: FollowupRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _ = current_user
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    summary = db.scalar(select(MeetingSummary).where(MeetingSummary.meeting_id == meeting_id).order_by(MeetingSummary.created_at.desc()))
    actions = db.scalars(select(ActionItem).where(ActionItem.meeting_id == meeting_id)).all()
    followup = await run_followup_agent(
        summary.summary if summary else "No summary available",
        [{"task": a.task, "owner_email": a.owner_email, "completed": a.completed} for a in actions],
    )
    recipients = [action.owner_email for action in actions] or [participant.email for participant in meeting.participants]
    delivery_result = {"status": "queued"}
    try:
        async_job = send_async_followup.delay(
            user_id=current_user.id,
            channel=payload.channel,
            recipients=recipients,
            subject=followup.get("subject", "Meeting follow-up"),
            body=followup.get("body", ""),
        )
        delivery_result = {"status": "queued", "task_id": async_job.id}
    except Exception:
        # We still persist follow-up logs even when background dispatch is unavailable.
        delivery_result = {"status": "not-delivered", "reason": "background_queue_unavailable"}
        try:
            delivery_result = await deliver_followup(
                db=db,
                user_id=current_user.id,
                channel=payload.channel,
                recipients=recipients,
                subject=followup.get("subject", "Meeting follow-up"),
                body=followup.get("body", ""),
            )
        except ValueError:
            delivery_result = {"status": "not-delivered", "reason": "integration_not_configured"}
    log = FollowupLog(meeting_id=meeting_id, channel=payload.channel, message=followup.get("body", ""))
    db.add(log)
    db.commit()
    return {
        "status": "sent",
        "channel": payload.channel,
        "subject": followup.get("subject", "Meeting follow-up"),
        "delivery": delivery_result,
    }
