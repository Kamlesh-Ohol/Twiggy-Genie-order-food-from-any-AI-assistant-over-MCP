from threading import Lock
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..auth import current_user
from ..models import User

from .controller import process_message
from .memory import ConversationMemory


router = APIRouter(
    prefix="/api/local",
    tags=["Local Agent"]
)


# Temporary in-memory conversation storage
conversations = {}
storage_lock = Lock()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: UUID | None = None


class ResetRequest(BaseModel):
    conversation_id: UUID


def get_conversation(user_id, conversation_id):

    with storage_lock:

        if conversation_id is None:

            conversation_id = uuid4()

            conversations[(user_id, conversation_id)] = (
                ConversationMemory(),
                Lock()
            )

        key = (user_id, conversation_id)

        if key not in conversations:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found. Start a new conversation."
            )

        memory, conversation_lock = conversations[key]

        return conversation_id, memory, conversation_lock


@router.post("/chat")
def local_chat(
    request: ChatRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    conversation_id, memory, conversation_lock = get_conversation(
        user.id,
        request.conversation_id
    )

    with conversation_lock:

        result = process_message(
            db,
            user,
            request.message,
            memory
        )

        return {
            "conversation_id": str(conversation_id),
            **result
        }


@router.post("/reset")
def reset_conversation(
    request: ResetRequest,
    user: User = Depends(current_user)
):

    conversation_id, memory, conversation_lock = get_conversation(
        user.id,
        request.conversation_id
    )

    with conversation_lock:
        memory.reset()

    return {
        "type": "reset",
        "message": "Conversation reset successfully.",
        "conversation_id": str(conversation_id)
    }