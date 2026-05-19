"""Machine tool spec aggregation."""

from app.agent.tools.machine_tools import capacity, flavors, inventory_tools, metric_tools, optimizations
from app.agent.tools.specs import AgentToolSpec, categorize_specs


def specs() -> list[AgentToolSpec]:
    """Return every machine tool spec in the legacy stable order."""
    inventory_specs = categorize_specs(inventory_tools.specs(), category="machines", subcategory="inventory")
    capacity_specs = categorize_specs(capacity.specs(), category="machines", subcategory="capacity")
    flavor_specs = categorize_specs(flavors.specs(), category="machines", subcategory="flavors")
    metric_specs = categorize_specs(metric_tools.specs(), category="machines", subcategory="metrics")
    optimization_specs = categorize_specs(
        optimizations.specs(),
        category="machines",
        subcategory="optimizations",
    )
    return [
        inventory_specs[0],
        inventory_specs[1],
        capacity_specs[0],
        inventory_specs[2],
        inventory_specs[3],
        inventory_specs[4],
        capacity_specs[1],
        capacity_specs[2],
        flavor_specs[0],
        flavor_specs[1],
        *metric_specs,
        *optimization_specs,
        capacity_specs[3],
    ]
