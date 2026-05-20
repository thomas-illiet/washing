"""Capability for listing machines for an application name."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.application import with_machine_display_names
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationMachinesByNameListArgs(PaginationArgs):
    """Arguments for application_machines_by_name_list."""

    name: str = Field(description="Application code.")
    environment: str | None = Field(default=None, description="Optional environment filter. Omit to include all environments.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


async def application_machines_by_name_list(
    context: AgentCapabilityContext,
    name: str,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machines for one application name across optional dimensions."""
    client = context.client()

    async def load_machines() -> dict[str, Any]:
        payload = await product_api.list_application_machines_by_name(
            client,
            name=name,
            environment=environment,
            region=region,
            platform_id=platform_id,
            offset=offset,
            limit=page_size,
        )
        return with_machine_display_names(payload)

    return await envelope(
        "Application machines listed.",
        load_machines,
        tool_name="application_machines_by_name_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "application_machines_by_name_list",
    "List machine names and hostnames for one application name. Omit environment to include all environments.",
    ApplicationMachinesByNameListArgs,
    application_machines_by_name_list,
    category="applications",
    subcategory="catalog",
)
