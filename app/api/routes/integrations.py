from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import IntegrationToken, User
from app.schemas.schemas import IntegrationConnectPayload, IntegrationOut
from app.utils.token_crypto import token_crypto

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.post("/connect", response_model=IntegrationOut, status_code=201)
def connect_integration(
    payload: IntegrationConnectPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.scalar(
        select(IntegrationToken).where(
            IntegrationToken.user_id == current_user.id,
            IntegrationToken.provider == payload.provider,
        )
    )
    encrypted = token_crypto.encrypt(payload.token)
    if existing:
        existing.encrypted_token = encrypted
        db.commit()
        db.refresh(existing)
        return IntegrationOut.model_validate(existing, from_attributes=True)

    row = IntegrationToken(
        user_id=current_user.id,
        provider=payload.provider,
        encrypted_token=encrypted,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return IntegrationOut.model_validate(row, from_attributes=True)


@router.get("", response_model=list[IntegrationOut])
def list_my_integrations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(IntegrationToken).where(IntegrationToken.user_id == current_user.id)
    ).all()
    return [IntegrationOut.model_validate(row, from_attributes=True) for row in rows]
