"""Shared Pydantic models used across multiple sheet models."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict

STRICT_CONFIG = ConfigDict(strict=True, extra="forbid")


class StrictBase(BaseModel):
    """Base class for all v6 models — strict mode + forbid extras.

    Every sheet model inherits from this to guarantee:
    - No silent type coercion (int 1 rejected where str expected)
    - Extra unknown fields raise ValidationError (catches typos)
    """
    model_config = STRICT_CONFIG


class CommonHeader(StrictBase):
    """Shared metadata header (rows 1-2) present on every sheet."""
    system_name: str
    subsystem_name: str | None = None
    phase: str
    screen_name_jp: str
    screen_name_physical: str
    category: str | None = None
    author: str
    updater: str | None = None
    created_date: str  # YYYY-MM-DD
    updated_date: str | None = None
    version: str
    screen_id: str
