"""Application tool spec aggregation."""

from app.agent.tools.application_tools import capacity, catalog, optimizations
from app.agent.tools.specs import AgentToolSpec, categorize_specs


def specs() -> list[AgentToolSpec]:
    """Return every application tool spec in the legacy stable order."""
    catalog_specs = categorize_specs(catalog.specs(), category="applications", subcategory="catalog")
    capacity_specs = categorize_specs(capacity.specs(), category="applications", subcategory="capacity")
    optimization_specs = categorize_specs(
        optimizations.specs(),
        category="applications",
        subcategory="optimizations",
    )
    return [
        *catalog_specs,
        capacity_specs[0],
        *optimization_specs,
        capacity_specs[1],
        capacity_specs[2],
    ]
