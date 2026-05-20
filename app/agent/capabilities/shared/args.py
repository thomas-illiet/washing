"""Shared Pydantic argument primitives for agent capabilities."""

from pydantic import BaseModel, ConfigDict, Field


class CapabilityArgs(BaseModel):
    """Base class for callable capability input contracts."""

    model_config = ConfigDict(extra="forbid")


class PaginationArgs(CapabilityArgs):
    """Common pagination fields."""

    offset: int = Field(default=0, ge=0, description="Zero-based offset for paginated results.")
    page_size: int = Field(default=25, ge=1, le=200, description="Number of results to return, from 1 to 200.")
