"""Machine metric tool spec aggregation."""

from app.agent.tools.machine_tools.metric_tools import history, summary, timeline
from app.agent.tools.specs import AgentToolSpec


def specs() -> list[AgentToolSpec]:
    """Return every machine metric tool spec in the legacy stable order."""
    return [
        *history.specs(),
        *summary.specs(),
        *timeline.specs(),
    ]
