"""Metadata MCP tool registrations."""

from fastmcp import FastMCP

from . import product_version_get


def register(mcp: FastMCP) -> None:
    """Register every metadata MCP tool."""

    product_version_get.register(mcp)


__all__ = ["register"]
