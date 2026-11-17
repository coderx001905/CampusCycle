from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints

DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=30)]
Password = Annotated[str, StringConstraints(min_length=12, max_length=128)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DriverCreate(InputModel):
    name: DisplayName
    email: EmailStr
    password: Password
    phone: Phone | None = None


class DriverUpdate(InputModel):
    name: DisplayName | None = None
    phone: Phone | None = None


class DriverStatusUpdate(InputModel):
    is_active: bool


class DriverItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    college_id: int | None
    name: str
    email: str
    phone: str | None = None
    role: str
    is_active: bool
    active_assignments_count: int = 0
    created_at: datetime
    updated_at: datetime
