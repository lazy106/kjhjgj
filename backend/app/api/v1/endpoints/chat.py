from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models.user import User
from app.schemas.insights import ChatIn, ChatOut
from app.services.insights_service import answer_chat

router = APIRouter()


@router.post("/chat", response_model=ChatOut)
def chat(
    payload: ChatIn,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> ChatOut:
    reply = answer_chat(db, current.id, payload.message)
    return ChatOut(reply=reply)
