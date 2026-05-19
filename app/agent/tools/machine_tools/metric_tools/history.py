"""Machine metric listing and history tools."""

from datetime import date
from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import MachineMetricHistoryListArgs, MachineMetricsListArgs, MachineScopedMetricHistoryArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.machine_tools.support.metrics import metric_history_envelope
from app.agent.tools.specs import AgentToolSpec


async def machine_metrics_list(
    context: AgentToolContext,
    metric_type: str,
    platform_id: int | None = None,
    machine_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List metric samples across machines for one metric type."""
    client = context.client()
    return await envelope(
        "Machine metrics listed.",
        lambda: product_api.list_machine_metrics(
            client,
            metric_type=metric_type,
            platform_id=platform_id,
            machine_id=machine_id,
            start=start,
            end=end,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_metrics_list",
        paginated=True,
    )


async def machine_metric_history_list(
    context: AgentToolContext,
    machine_id: int,
    metric_type: str,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List metric history for one machine and one metric type."""
    return await metric_history_envelope(
        context,
        machine_id=machine_id,
        metric_type=metric_type,
        start=start,
        end=end,
        offset=offset,
        page_size=page_size,
        tool_name="machine_metric_history_list",
        message="Machine metric history listed.",
    )


async def machine_cpu_metric_history_list(
    context: AgentToolContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List CPU metric history for one machine."""
    return await _scoped_history(context, machine_id, "cpu", start, end, offset, page_size, "CPU")


async def machine_ram_metric_history_list(
    context: AgentToolContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List RAM metric history for one machine."""
    return await _scoped_history(context, machine_id, "ram", start, end, offset, page_size, "RAM")


async def machine_disk_metric_history_list(
    context: AgentToolContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List disk metric history for one machine."""
    return await _scoped_history(context, machine_id, "disk", start, end, offset, page_size, "disk")


async def _scoped_history(
    context: AgentToolContext,
    machine_id: int,
    metric_type: str,
    start: date | None,
    end: date | None,
    offset: int,
    page_size: int,
    title: str,
) -> dict[str, Any]:
    """Return one named metric history envelope."""
    return await metric_history_envelope(
        context,
        machine_id=machine_id,
        metric_type=metric_type,
        start=start,
        end=end,
        offset=offset,
        page_size=page_size,
        tool_name=f"machine_{metric_type}_metric_history_list",
        message=f"Machine {title} metric history listed.",
    )


def specs() -> list[AgentToolSpec]:
    """Return machine metric history tool specs."""
    scoped_history = MachineScopedMetricHistoryArgs
    return [
        AgentToolSpec("machine_metrics_list", "List metric samples across machines.", MachineMetricsListArgs, machine_metrics_list),
        AgentToolSpec(
            "machine_metric_history_list",
            "List metric history for one machine and metric type.",
            MachineMetricHistoryListArgs,
            machine_metric_history_list,
        ),
        AgentToolSpec("machine_cpu_metric_history_list", "List CPU metric history for one machine.", scoped_history, machine_cpu_metric_history_list),
        AgentToolSpec("machine_ram_metric_history_list", "List RAM metric history for one machine.", scoped_history, machine_ram_metric_history_list),
        AgentToolSpec("machine_disk_metric_history_list", "List disk metric history for one machine.", scoped_history, machine_disk_metric_history_list),
    ]
