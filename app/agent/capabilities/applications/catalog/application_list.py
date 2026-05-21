"""Capability for listing applications."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationListArgs(PaginationArgs):
    """Arguments for application_list."""

    environment: str | None = Field(default=None, description="Optional application environment.")
    region: str | None = Field(default=None, description="Optional application region.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    has_sync_error: bool | None = Field(default=None, description="Filter applications with or without sync errors.")


async def application_list(
    context: AgentCapabilityContext,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    has_sync_error: bool | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List applications with explicit filters and pagination."""
    client = context.client()
    return await envelope(
        "Applications listed.",
        lambda: product_api.list_applications(
            client,
            environment=environment,
            region=region,
            platform_id=platform_id,
            has_sync_error=has_sync_error,
            offset=offset,
            limit=page_size,
        ),
        tool_name="application_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "application_list",
    "List applications with filters and pagination.",
    ApplicationListArgs,
    application_list,
    category="applications",
    subcategory="catalog",
)
