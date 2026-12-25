"""Database models.

Every model is imported here so its table is registered on Base.metadata,
which Alembic compares against when generating migrations.
"""

from app.core.database import Base
from app.models.conversation import Conversation, Message
from app.models.google_credential import GoogleCredential
from app.models.memory import Memory
from app.models.pending_action import PendingAction
from app.models.revoked_token import RevokedToken
from app.models.settings import UserSettings
from app.models.task import Task
from app.models.user import User

__all__ = [
    "Base",
    "Conversation",
    "GoogleCredential",
    "Memory",
    "Message",
    "PendingAction",
    "RevokedToken",
    "Task",
    "User",
    "UserSettings",
]
