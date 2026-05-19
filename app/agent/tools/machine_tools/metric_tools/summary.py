"""Machine metric summary tools."""

from datetime import date
from typing import Any

from app.agent.tools.args import MachineScopedMetricSummaryArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.machine_tools.support.metrics import metric_summary_envelope
from app.agent.tools.specs import AgentToolSpec


async def machine_cpu_metric_summary_get(
    context: AgentToolContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    sample_limit: int = 200,
) -> dict[str, Any]:
    """Summarize CPU metric history for one machine."""
    return await _scoped_summary(context, machine_id, "cpu", start, end, sample_limit, "CPU")


async def machine_ram_metric_summary_get(
    context: AgentToolContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    sample_limit: int = 200,
) -> dict[str, Any]:
    """Summarize RAM metric history for one machine."""
    return await _scoped_summary(context, machine_id, "ram", start, end, sample_limit, "RAM")


async def machine_disk_metric_summary_get(
    context: AgentToolContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    sample_limit: int = 200,
) -> dict[str, Any]:
    """Summarize disk metric history for one machine."""
    return await _scoped_summary(context, machine_id, "disk", start, end, sample_limit, "disk")


async def _scoped_summary(
    context: AgentToolContext,
    machine_id: int,
    metric_type: str,
    start: date | None,
    end: date | None,
    sample_limit: int,
    title: str,
) -> dict[str, Any]:
    """Return one named metric summary envelope."""
    return await metric_summary_envelope(
        context,
        machine_id=machine_id,
        metric_type=metric_type,
        start=start,
        end=end,
        sample_limit=sample_limit,
        tool_name=f"machine_{metric_type}_metric_summary_get",
        message=f"Machine {title} metric summary loaded.",
    )


def specs() -> list[AgentToolSpec]:
    """Return machine metric summary tool specs."""
    scoped_summary = MachineScopedMetricSummaryArgs
    return [
        AgentToolSpec("machine_cpu_metric_summary_get", "Summarize CPU metric history for one machine.", scoped_summary, machine_cpu_metric_summary_get),
        AgentToolSpec("machine_ram_metric_summary_get", "Summarize RAM metric history for one machine.", scoped_summary, machine_ram_metric_summary_get),
        AgentToolSpec("machine_disk_metric_summary_get", "Summarize disk metric history for one machine.", scoped_summary, machine_disk_metric_summary_get),
    ]
