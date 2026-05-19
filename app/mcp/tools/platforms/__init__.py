"""Platform MCP tool registrations."""

from fastmcp import FastMCP

from . import platform_get, platform_list


def register(mcp: FastMCP) -> None:
    """Register every platform MCP tool."""

    for module in (platform_list, platform_get):
        module.register(mcp)


__all__ = ["register"]
