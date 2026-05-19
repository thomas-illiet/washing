"""Server-Sent Event helpers for the agent service."""

import json
from typing import Any

from app.agent.api.schemas import AgentEvent


def agent_event(event_type: str, data: dict[str, Any]) -> AgentEvent:
    """Build one public agent event."""
    return AgentEvent(type=event_type, data=data)  # type: ignore[arg-type]


def sse_event(event: AgentEvent) -> str:
    """Serialize one agent event as a Server-Sent Event frame."""
    return f"event: {event.type}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"
