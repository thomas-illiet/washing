"""Machine detail, capacity, and capacity review tools."""

from datetime import date
from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import MachineGetArgs, MachineScopedMetricSummaryArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.machine_tools.support.capacity import capacity_from_machine, machine_reclaimable_resources
from app.agent.tools.machine_tools.support.identity import machine_identity
from app.agent.tools.machine_tools.support.metrics import metric_summary
from app.agent.tools.specs import AgentToolSpec


async def machine_get(context: AgentToolContext, machine_id: int) -> dict[str, Any]:
    """Get machine detail with latest metrics and current optimization."""
    client = context.client()

    async def load_machine_detail() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        latest_metrics = await product_api.get_machine_latest_metrics(client, machine_id)
        current_optimization = await product_api.get_machine_current_optimization(client, machine_id)
        return {
            "machine": machine,
            "latest_metrics": latest_metrics,
            "current_optimization": current_optimization,
        }

    return await envelope("Machine loaded.", load_machine_detail, tool_name="machine_get")


async def machine_current_capacity_get(context: AgentToolContext, machine_id: int) -> dict[str, Any]:
    """Get current CPU, RAM, and disk allocation for one machine."""
    client = context.client()

    async def load_capacity() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        return {
            "machine": machine_identity(machine),
            "current_capacity": capacity_from_machine(machine),
        }

    return await envelope("Machine current capacity loaded.", load_capacity, tool_name="machine_current_capacity_get")


async def machine_reclaimable_capacity_get(context: AgentToolContext, machine_id: int) -> dict[str, Any]:
    """Calculate CPU and RAM reclaimable capacity for one machine."""
    client = context.client()

    async def load_reclaimable() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        optimization = await product_api.get_machine_current_optimization(client, machine_id)
        return {
            "machine": machine_identity(machine),
            "current_capacity": capacity_from_machine(machine),
            "optimization_status": optimization.get("status") if optimization else None,
            "optimization_action": optimization.get("action") if optimization else None,
            "computed_at": optimization.get("computed_at") if optimization else None,
            "resources": machine_reclaimable_resources(optimization),
        }

    return await envelope(
        "Machine reclaimable capacity calculated.",
        load_reclaimable,
        tool_name="machine_reclaimable_capacity_get",
    )


async def machine_capacity_review_get(
    context: AgentToolContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    sample_limit: int = 200,
) -> dict[str, Any]:
    """Get machine identity, capacity, metrics, flavor history, and optimization."""
    client = context.client()

    async def load_review() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        latest_metrics = await product_api.get_machine_latest_metrics(client, machine_id)
        optimization = await product_api.get_machine_current_optimization(client, machine_id)
        flavor_history = await product_api.list_machine_flavor_history(client, machine_id, limit=25)
        summaries = {
            scope: metric_summary(
                await product_api.list_machine_metric_history(
                    client,
                    machine_id=machine_id,
                    metric_type=scope,
                    start=start,
                    end=end,
                    limit=sample_limit,
                ),
                scope,
            )
            for scope in ("cpu", "ram", "disk")
        }
        return {
            "machine": machine,
            "current_capacity": capacity_from_machine(machine),
            "latest_metrics": latest_metrics,
            "metric_summaries": summaries,
            "flavor_history": {
                "total": flavor_history.get("total", 0),
                "items": flavor_history.get("items", []),
            },
            "current_optimization": optimization,
            "reclaimable_capacity": machine_reclaimable_resources(optimization),
        }

    return await envelope("Machine capacity review loaded.", load_review, tool_name="machine_capacity_review_get")


def specs() -> list[AgentToolSpec]:
    """Return machine detail and capacity tool specs."""
    return [
        AgentToolSpec("machine_get", "Get machine detail with latest metrics and optimization.", MachineGetArgs, machine_get),
        AgentToolSpec(
            "machine_current_capacity_get",
            "Get current CPU, RAM, and disk allocation for one machine.",
            MachineGetArgs,
            machine_current_capacity_get,
        ),
        AgentToolSpec(
            "machine_reclaimable_capacity_get",
            "Calculate CPU and RAM reclaimable capacity for one machine.",
            MachineGetArgs,
            machine_reclaimable_capacity_get,
        ),
        AgentToolSpec(
            "machine_capacity_review_get",
            "Get machine identity, capacity, metrics, flavor history, and optimization.",
            MachineScopedMetricSummaryArgs,
            machine_capacity_review_get,
        ),
    ]
