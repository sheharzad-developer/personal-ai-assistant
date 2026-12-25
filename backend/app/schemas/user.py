import uuid
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    timezone: str
    memory_enabled: bool
    created_at: datetime


class UserUpdate(BaseModel):
    """Settings the user can change. Fields left out stay as they are."""

    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str | None = Field(default=None, min_length=1, max_length=100)
    timezone: str | None = None
    memory_enabled: bool | None = None

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                ZoneInfo(value)
            except (ZoneInfoNotFoundError, ValueError):
                raise ValueError("Unknown time zone. Use a name like Asia/Karachi or Europe/London.")
        return value


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    theme: Literal["system", "light", "dark"]
    default_task_priority: Literal["low", "medium", "high"]
    updated_at: datetime


class SettingsUpdate(BaseModel):
    """Fields left out stay as they are."""

    theme: Literal["system", "light", "dark"] | None = None
    default_task_priority: Literal["low", "medium", "high"] | None = None
