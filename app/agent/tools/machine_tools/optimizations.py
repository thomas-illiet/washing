"""Machine optimization tools."""

from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import MachineGetArgs, MachineOptimizationsListArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.specs import AgentToolSpec


async def machine_optimizations_list(
    context: AgentToolContext,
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


async def machine_optimization_get(context: AgentToolContext, machine_id: int) -> dict[str, Any]:
    """Get current optimization for one machine."""
    client = context.client()
    return await envelope(
        "Machine optimization loaded.",
        lambda: product_api.get_machine_optimization(client, machine_id),
        tool_name="machine_optimization_get",
    )


def specs() -> list[AgentToolSpec]:
    """Return machine optimization tool specs."""
    return [
        AgentToolSpec(
            "machine_optimizations_list",
            "List current machine optimizations with inventory filters.",
            MachineOptimizationsListArgs,
            machine_optimizations_list,
        ),
        AgentToolSpec("machine_optimization_get", "Get current optimization for one machine.", MachineGetArgs, machine_optimization_get),
    ]
