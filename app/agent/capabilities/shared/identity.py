"""Machine identity support helpers."""

from typing import Any


def machine_identity(machine: dict[str, Any]) -> dict[str, Any]:
    """Return stable machine identity fields for composite outputs."""
    return {
        "id": machine.get("id"),
        "hostname": machine.get("hostname"),
        "external_id": machine.get("external_id"),
        "application": machine.get("application"),
        "environment": machine.get("environment"),
        "region": machine.get("region"),
        "platform_id": machine.get("platform_id"),
    }


def resolution_label(candidate_count: int) -> str:
    """Return a compact resolution label for identity search results."""
    if candidate_count == 0:
        return "not_found"
    if candidate_count == 1:
        return "unique"
    return "ambiguous"
