"""Capability for listing machines."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineListArgs(PaginationArgs):
    """Arguments for machine_list."""

    application_id: int | None = Field(default=None, gt=0, description="Optional application id.")
    application_name: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


async def machine_list(
    context: AgentCapabilityContext,
    application_id: int | None = None,
    application_name: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machines with application and dimension filters."""
    client = context.client()
    return await envelope(
        "Machines listed.",
        lambda: product_api.list_machines(
            client,
            application_id=application_id,
            application_name=application_name,
            environment=environment,
            region=region,
            platform_id=platform_id,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_list",
    "List machines with application and dimension filters.",
    MachineListArgs,
    machine_list,
    category="machines",
    subcategory="inventory",
)
