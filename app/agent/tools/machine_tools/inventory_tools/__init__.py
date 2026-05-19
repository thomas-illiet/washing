"""Machine inventory tool spec aggregation."""

from app.agent.tools.machine_tools.inventory_tools import identity, listing
from app.agent.tools.specs import AgentToolSpec


def specs() -> list[AgentToolSpec]:
    """Return every machine inventory tool spec in the legacy stable order."""
    return [
        *listing.specs(),
        *identity.specs(),
    ]
