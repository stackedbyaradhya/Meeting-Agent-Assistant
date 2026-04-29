from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.models import IntegrationToken, Meeting, Role, User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users")
def admin_users(
    _: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return [{"id": u.id, "email": u.email, "name": u.full_name, "role": u.role} for u in users]


@router.get("/stats")
def admin_stats(_: User = Depends(require_roles(Role.ADMIN)), db: Session = Depends(get_db)):
    return {
        "users": db.scalar(select(func.count(User.id))) or 0,
        "meetings": db.scalar(select(func.count(Meeting.id))) or 0,
    }


@router.get("/integrations")
def admin_integrations(_: User = Depends(require_roles(Role.ADMIN)), db: Session = Depends(get_db)):
    rows = db.scalars(select(IntegrationToken)).all()
    return [{"provider": r.provider, "user_id": r.user_id, "created_at": r.created_at} for r in rows]
