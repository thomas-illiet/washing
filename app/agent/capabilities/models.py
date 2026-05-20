"""Structured response models for agent-owned capabilities."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentToolData(BaseModel):
    """Base model for public tool payloads."""

    model_config = {"extra": "allow"}


class AgentToolPagination(BaseModel):
    """Pagination metadata returned by paginated tools."""

    cursor: str | None = None
    page_size: int | None = None
    total: int | None = None


class AgentToolEnvelope(BaseModel):
    """Common envelope returned by every internal agent tool."""

    status: Literal["success", "failed"]
    message: str
    data: dict[str, Any] = Field(default_factory=dict)
    pagination: AgentToolPagination | None = None
    error: str | None = None
