"""Application MCP tool registrations."""

from fastmcp import FastMCP

from . import (
    application_capacity_review_get,
    application_environments_list,
    application_get,
    application_list,
    application_machines_list,
    application_optimizations_get,
    application_optimizations_list,
    application_reclaimable_capacity_get,
    application_regions_list,
    application_search,
    application_stats_get,
)


def register(mcp: FastMCP) -> None:
    """Register every application MCP tool."""

    for module in (
        application_list,
        application_search,
        application_get,
        application_regions_list,
        application_environments_list,
        application_machines_list,
        application_stats_get,
        application_optimizations_list,
        application_optimizations_get,
        application_capacity_review_get,
        application_reclaimable_capacity_get,
    ):
        module.register(mcp)


__all__ = ["register"]
