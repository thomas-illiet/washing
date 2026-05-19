"""Structured response models for agent-owned tools."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class AgentToolModel(BaseModel):
    """Base model for public tool payloads."""

    model_config = ConfigDict(extra="forbid")


class AgentToolPagination(AgentToolModel):
    """Pagination metadata returned by paginated tools."""

    cursor: str | None = None
    page_size: int
    total: int


class AgentToolEnvelope(AgentToolModel):
    """Common envelope returned by every internal agent tool."""

    status: Literal["success", "failed"]
    message: str
    data: dict[str, Any] = Field(default_factory=dict)
    pagination: AgentToolPagination | None = None
    error: str | None = None

