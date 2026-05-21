"""Capability for searching applications."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationSearchArgs(PaginationArgs):
    """Arguments for application_search."""

    query: str = Field(description="Free-text application search term.")
    environment: str | None = Field(default=None, description="Optional application environment.")
    region: str | None = Field(default=None, description="Optional application region.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    has_sync_error: bool | None = Field(default=None, description="Filter applications with or without sync errors.")


async def application_search(
    context: AgentCapabilityContext,
    query: str,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    has_sync_error: bool | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Search applications by text plus optional filters."""
    client = context.client()
    return await envelope(
        "Applications searched.",
        lambda: product_api.list_applications(
            client,
            q=query,
            environment=environment,
            region=region,
            platform_id=platform_id,
            has_sync_error=has_sync_error,
            offset=offset,
            limit=page_size,
        ),
        tool_name="application_search",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "application_search",
    "Search applications by text and optional filters.",
    ApplicationSearchArgs,
    application_search,
    category="applications",
    subcategory="catalog",
)
