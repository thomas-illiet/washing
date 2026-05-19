"""MCP tool registrations."""

from fastmcp import FastMCP

from . import applications, machines, metadata, platforms


def register_tools(mcp: FastMCP) -> None:
    """Register every read-only MCP tool."""

    for module in (
        metadata,
        platforms,
        applications,
        machines,
    ):
        module.register(mcp)


__all__ = ["register_tools"]
