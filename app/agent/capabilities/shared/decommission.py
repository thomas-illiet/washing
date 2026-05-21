"""Helpers for decommission candidate capabilities."""

from typing import Any

from app.agent.capabilities.shared.application import machine_with_display_name


def decommission_candidate_from_average(average: dict[str, Any]) -> dict[str, Any]:
    """Return a decommission-focused view of one metric average response."""
    status = average.get("status")
    candidate = status == "ok" and bool(average.get("below_threshold"))
    reason = "insufficient_data"
    if status == "ok":
        reason = "average_cpu_below_or_equal_threshold" if candidate else "average_cpu_above_threshold"

    machine = average.get("machine")
    if isinstance(machine, dict):
        machine = machine_with_display_name(machine)

    return {
        **average,
        "machine": machine,
        "candidate": candidate,
        "reason": reason,
    }
