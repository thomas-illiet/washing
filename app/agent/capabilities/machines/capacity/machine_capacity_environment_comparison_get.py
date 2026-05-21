"""Capability for environment capacity ratios."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineCapacityEnvironmentComparisonGetArgs(CapabilityArgs):
    """Arguments for machine_capacity_environment_comparison_get."""

    baseline_environment: str = Field(
        default="PRD",
        description="Baseline environment segment, for example PRD or PROD.",
    )
    comparison_environment: str = Field(
        default="NON_PRD",
        description="Comparison environment segment, for example NON_PRD, NON_PROD, DEV, or STAGING.",
    )
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    application: str | None = Field(default=None, description="Optional application code.")
    region: str | None = Field(default=None, description="Optional region filter.")
    include_costs: bool = Field(default=False, description="Include cost ratios from platform prices.")


async def machine_capacity_environment_comparison_get(
    context: AgentCapabilityContext,
    baseline_environment: str = "PRD",
    comparison_environment: str = "NON_PRD",
    platform_id: int | None = None,
    application: str | None = None,
    region: str | None = None,
    include_costs: bool = False,
) -> dict[str, Any]:
    """Compare capacity totals and ratios between two environment segments."""
    client = context.client()
    return await envelope(
        "Machine capacity environment comparison loaded.",
        lambda: product_api.get_machine_capacity_environment_comparison(
            client,
            baseline_environment=baseline_environment,
            comparison_environment=comparison_environment,
            platform_id=platform_id,
            application=application,
            region=region,
            include_costs=include_costs,
        ),
        tool_name="machine_capacity_environment_comparison_get",
    )


SPEC = AgentCapabilitySpec(
    "machine_capacity_environment_comparison_get",
    "Compare capacity totals and ratios between environment segments such as PRD and NON_PRD.",
    MachineCapacityEnvironmentComparisonGetArgs,
    machine_capacity_environment_comparison_get,
    category="machines",
    subcategory="capacity",
)
