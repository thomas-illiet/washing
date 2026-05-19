"""Machine capacity support helpers."""

from typing import Any

from app.agent.tools.machine_tools.support.common import as_float, mb_to_gb


def capacity_from_machine(machine: dict[str, Any]) -> dict[str, Any]:
    """Return current machine capacity with explicit units."""
    return {
        "cpu": {"value": machine.get("cpu"), "unit": "cores"},
        "ram": {"value": machine.get("ram_mb"), "unit": "mb", "gb": mb_to_gb(as_float(machine.get("ram_mb")))},
        "disk": {"value": machine.get("disk_mb"), "unit": "mb", "gb": mb_to_gb(as_float(machine.get("disk_mb")))},
    }


def machine_reclaimable_resources(optimization: dict[str, Any] | None) -> dict[str, Any]:
    """Calculate CPU and RAM reclaimable capacity from a machine optimization."""
    if not optimization:
        return {
            "cpu": empty_reclaimable("cores"),
            "ram": empty_reclaimable("mb"),
        }
    resources = optimization.get("resources", {})
    return {
        "cpu": resource_reclaimable(resources.get("cpu", {})),
        "ram": resource_reclaimable(resources.get("ram", {})),
    }


def resource_reclaimable(resource: dict[str, Any]) -> dict[str, Any]:
    """Calculate reclaimable and additional capacity for one resource."""
    unit = resource.get("unit")
    current = as_float(resource.get("current"))
    recommended = as_float(resource.get("recommended"))
    delta = recommended - current if current is not None and recommended is not None else None
    reclaimable = max(0.0, -delta) if delta is not None else 0.0
    additional = max(0.0, delta) if delta is not None else 0.0
    return {
        "status": resource.get("status"),
        "action": resource.get("action"),
        "unit": unit,
        "current": current,
        "recommended": recommended,
        "delta": delta,
        "reclaimable_capacity": reclaimable,
        "additional_capacity": additional,
        "reclaimable_gb": mb_to_gb(reclaimable, unit),
        "additional_gb": mb_to_gb(additional, unit),
        "utilization_percent": resource.get("utilization_percent"),
        "reason": resource.get("reason"),
    }


def empty_reclaimable(unit: str) -> dict[str, Any]:
    """Return an empty reclaimable payload when no optimization exists."""
    return {
        "status": None,
        "action": None,
        "unit": unit,
        "current": None,
        "recommended": None,
        "delta": None,
        "reclaimable_capacity": 0.0,
        "additional_capacity": 0.0,
        "reclaimable_gb": None,
        "additional_gb": None,
        "utilization_percent": None,
        "reason": "optimization_unavailable",
    }
