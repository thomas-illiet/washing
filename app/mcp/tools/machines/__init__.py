"""Machine MCP tool registrations."""

from fastmcp import FastMCP

from . import (
    machine_capacity_reclaimable_get,
    machine_capacity_review_get,
    machine_cpu_metric_history_list,
    machine_cpu_metric_summary_get,
    machine_current_capacity_get,
    machine_disk_metric_history_list,
    machine_disk_metric_summary_get,
    machine_find_by_external_id,
    machine_find_by_name,
    machine_flavor_history_list,
    machine_flavor_timeline_get,
    machine_get,
    machine_identity_resolve,
    machine_latest_metrics_get,
    machine_list,
    machine_metric_and_flavor_timeline_get,
    machine_metric_history_list,
    machine_metrics_list,
    machine_optimization_get,
    machine_optimizations_list,
    machine_ram_metric_history_list,
    machine_ram_metric_summary_get,
    machine_search,
)


def register(mcp: FastMCP) -> None:
    """Register every machine MCP tool."""

    for module in (
        machine_list,
        machine_search,
        machine_get,
        machine_find_by_name,
        machine_find_by_external_id,
        machine_identity_resolve,
        machine_current_capacity_get,
        machine_capacity_reclaimable_get,
        machine_flavor_history_list,
        machine_flavor_timeline_get,
        machine_metrics_list,
        machine_metric_history_list,
        machine_cpu_metric_history_list,
        machine_ram_metric_history_list,
        machine_disk_metric_history_list,
        machine_cpu_metric_summary_get,
        machine_ram_metric_summary_get,
        machine_disk_metric_summary_get,
        machine_metric_and_flavor_timeline_get,
        machine_latest_metrics_get,
        machine_optimizations_list,
        machine_optimization_get,
        machine_capacity_review_get,
    ):
        module.register(mcp)


__all__ = ["register"]
