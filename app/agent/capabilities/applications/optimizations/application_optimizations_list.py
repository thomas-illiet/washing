"""Capability for listing application machine optimizations."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationOptimizationsListArgs(PaginationArgs):
    """Arguments for application_optimizations_list."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")


async def application_optimizations_list(
    context: AgentCapabilityContext,
    application_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List current machine optimizations represented by one application."""
    client = context.client()
    return await envelope(
        "Application machine optimizations listed.",
        lambda: product_api.list_application_optimizations(client, application_id, offset=offset, limit=page_size),
        tool_name="application_optimizations_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "application_optimizations_list",
    "List machine optimizations for one application.",
    ApplicationOptimizationsListArgs,
    application_optimizations_list,
    category="applications",
    subcategory="optimizations",
)
