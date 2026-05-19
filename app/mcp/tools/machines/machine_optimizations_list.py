"""MCP tool for listing machine optimizations."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_machine_optimizations
from app.mcp.core.shared import (
    Offset,
    OptionalApplicationCode,
    OptionalDimension,
    OptionalMachineOptimizationAction,
    OptionalMachineOptimizationStatus,
    OptionalPositiveInt,
    PageSize,
    ReadOnlyToolAnnotations,
)
from internal.contracts.http.resources import MachineOptimizationRead


def register(mcp: FastMCP) -> None:
    """Register the machine_optimizations_list tool."""

    @mcp.tool(
        name="machine_optimizations_list",
        title="List Machine Optimizations",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "optimizations"},
    )
    async def machine_optimizations_list(
        ctx: Context,
        platform_id: OptionalPositiveInt = None,
        machine_id: OptionalPositiveInt = None,
        application: OptionalApplicationCode = None,
        environment: OptionalDimension = None,
        region: OptionalDimension = None,
        status: OptionalMachineOptimizationStatus = None,
        action: OptionalMachineOptimizationAction = None,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineOptimizationRead]]:
        """List current machine optimizations with inventory filters."""

        return await envelope(
            "Machine optimizations listed.",
            lambda: list_machine_optimizations(
                ctx,
                platform_id=platform_id,
                machine_id=machine_id,
                application=application,
                environment=environment,
                region=region,
                status=status,
                action=action,
                offset=offset,
                limit=page_size,
            ),
            tool_name="machine_optimizations_list",
            paginated=True,
            data_model=MCPPaginatedData[MachineOptimizationRead],
        )


__all__ = ["register"]
