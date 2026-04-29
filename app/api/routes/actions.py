from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import ensure_meeting_access, ensure_meeting_manage_access, get_current_user
from app.db.session import get_db
from app.models.models import ActionItem, User
from app.schemas.schemas import ActionCompletePayload, ActionItemOut, ActionReassignPayload

router = APIRouter(prefix="/actions", tags=["actions"])


@router.patch("/{action_id}/complete", response_model=ActionItemOut)
def complete_action(action_id: str, payload: ActionCompletePayload, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    action = db.get(ActionItem, action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Action item not found")
    _ = ensure_meeting_access(db, current_user, action.meeting_id)
    if current_user.role.value == "member" and current_user.email != action.owner_email:
        raise HTTPException(status_code=403, detail="Only owner can complete this action")
    action.completed = payload.completed
    db.commit()
    db.refresh(action)
    return ActionItemOut.model_validate(action, from_attributes=True)


@router.patch("/{action_id}/reassign", response_model=ActionItemOut)
def reassign_action(action_id: str, payload: ActionReassignPayload, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    action = db.get(ActionItem, action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Action item not found")
    _ = ensure_meeting_manage_access(db, current_user, action.meeting_id)
    action.owner_email = str(payload.owner_email)
    db.commit()
    db.refresh(action)
    return ActionItemOut.model_validate(action, from_attributes=True)
