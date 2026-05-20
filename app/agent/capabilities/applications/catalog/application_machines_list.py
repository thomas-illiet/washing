"""Capability for listing machines for one application row."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.application import with_machine_display_names
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationMachinesListArgs(PaginationArgs):
    """Arguments for application_machines_list."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")


async def application_machines_list(
    context: AgentCapabilityContext,
    application_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machines represented by one application projection row."""
    client = context.client()

    async def load_machines() -> dict[str, Any]:
        payload = await product_api.list_application_machines(client, application_id, offset=offset, limit=page_size)
        return with_machine_display_names(payload)

    return await envelope(
        "Application machines listed.",
        load_machines,
        tool_name="application_machines_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "application_machines_list",
    "List machine names and hostnames for one application.",
    ApplicationMachinesListArgs,
    application_machines_list,
    category="applications",
    subcategory="catalog",
)
