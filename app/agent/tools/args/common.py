"""Shared LangChain tool argument schemas."""

from pydantic import BaseModel, ConfigDict, Field


class ToolArgs(BaseModel):
    """Base class for tool input contracts."""

    model_config = ConfigDict(extra="forbid")


class EmptyArgs(ToolArgs):
    """No-argument tool contract."""


class PaginationArgs(ToolArgs):
    """Common pagination fields."""

    offset: int = Field(default=0, ge=0, description="Zero-based offset for paginated results.")
    page_size: int = Field(default=25, ge=1, le=200, description="Number of results to return, from 1 to 200.")
