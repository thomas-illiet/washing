"""Capability for listing machine optimizations."""

from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


OptimizationStatus = Literal["ready", "partial", "error"]
OptimizationAction = Literal["scale_up", "scale_down", "mixed", "keep", "insufficient_data", "unavailable"]


class MachineOptimizationsListArgs(PaginationArgs):
    """Arguments for machine_optimizations_list."""

    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    machine_id: int | None = Field(default=None, gt=0, description="Optional machine id.")
    application: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    status: OptimizationStatus | None = Field(default=None, description="Optional optimization status filter.")
    action: OptimizationAction | None = Field(default=None, description="Optional optimization action filter.")


async def machine_optimizations_list(
    context: AgentCapabilityContext,
    platform_id: int | None = None,
    machine_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    status: str | None = None,
    action: str | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List current machine optimizations with inventory filters."""
    client = context.client()
    return await envelope(
        "Machine optimizations listed.",
        lambda: product_api.list_machine_optimizations(
            client,
            platform_id=platform_id,
            machine_id=machine_id,
            application=application,
            environment=environment,
            region=region,
            status=status,
            action=action,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_optimizations_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_optimizations_list",
    "List current machine optimizations with inventory filters.",
    MachineOptimizationsListArgs,
    machine_optimizations_list,
    category="machines",
    subcategory="optimizations",
)
