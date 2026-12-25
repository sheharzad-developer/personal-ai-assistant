from typing import Literal

from pydantic import BaseModel

from app.schemas.chat import ActionOut, MessageOut


class DecisionRequest(BaseModel):
    decision: Literal["approved", "declined"]


class DecisionResponse(BaseModel):
    action: ActionOut  # final status plus a user-readable outcome_message
    message: MessageOut  # the assistant message added to the conversation
