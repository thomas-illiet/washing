"""Platform LangChain tool argument schemas."""

from pydantic import Field

from app.agent.tools.args.common import PaginationArgs, ToolArgs


class PlatformListArgs(PaginationArgs):
    """Arguments for platform_list."""


class PlatformGetArgs(ToolArgs):
    """Arguments for platform_get."""

    platform_id: int = Field(gt=0, description="Platform id returned by platform_list.")
