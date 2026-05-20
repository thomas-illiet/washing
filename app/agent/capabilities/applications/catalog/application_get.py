"""Capability for loading one application."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationGetArgs(CapabilityArgs):
    """Arguments for application_get."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")


async def application_get(context: AgentCapabilityContext, application_id: int) -> dict[str, Any]:
    """Get a short application detail by id."""
    client = context.client()
    return await envelope(
        "Application loaded.",
        lambda: product_api.get_application(client, application_id),
        tool_name="application_get",
    )


SPEC = AgentCapabilitySpec(
    "application_get",
    "Get one application by id.",
    ApplicationGetArgs,
    application_get,
    category="applications",
    subcategory="catalog",
)
