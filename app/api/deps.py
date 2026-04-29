from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.models import Meeting, MeetingParticipant, Role, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = payload.get("sub")
        if not user_id:
            raise credentials_exception
    except JWTError as exc:
        raise credentials_exception from exc

    user = db.get(User, user_id)
    if not user:
        raise credentials_exception
    return user


def require_roles(*allowed: Role):
    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient privileges")
        return current_user

    return checker


def ensure_meeting_access(db: Session, current_user: User, meeting_id: str) -> Meeting:
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if current_user.role == Role.ADMIN:
        return meeting
    if meeting.organizer_id == current_user.id:
        return meeting

    participant = db.scalar(
        select(MeetingParticipant).where(
            and_(
                MeetingParticipant.meeting_id == meeting_id,
                MeetingParticipant.email == current_user.email,
            )
        )
    )
    if participant:
        return meeting
    raise HTTPException(status_code=403, detail="Not authorized")


def ensure_meeting_manage_access(db: Session, current_user: User, meeting_id: str) -> Meeting:
    meeting = ensure_meeting_access(db, current_user, meeting_id)
    if current_user.role == Role.ADMIN or meeting.organizer_id == current_user.id:
        return meeting
    raise HTTPException(status_code=403, detail="Only organizer/admin can manage meeting")
