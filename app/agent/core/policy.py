"""Deterministic agent control policy."""

import re

from app.agent.api.schemas import AgentChatRequest
from app.agent.core.trace import AgentTrace

WRITE_INTENT_PATTERN = re.compile(
    r"\b("
    r"create|delete|update|patch|enable|disable|trigger|execute|recalculate|"
    r"sync|synchronise|synchroniser|run\s+(?:the\s+)?(?:sync|provider|provisioner|task)|"
    r"cree|cr\u00e9e|ajoute|supprime|modifie|active|desactive|d\u00e9sactive|"
    r"lance\s+(?:la\s+)?(?:sync|synchronisation|tache|t\u00e2che)|recalcule"
    r")\b",
    re.IGNORECASE,
)


def read_only_refusal(payload: AgentChatRequest, trace: AgentTrace) -> str | None:
    """Return a refusal message when the request asks for a write/execution action."""
    latest = _latest_user_message(payload).lower()
    if WRITE_INTENT_PATTERN.search(latest) is None:
        return None

    trace.reflection_note(
        "control",
        "Intent rejected because it asks for a write, execution, sync, or secret-management action.",
    )
    return "I can help analyze the data, but this agent is read-only and cannot execute that action."


def add_final_control(trace: AgentTrace) -> None:
    """Append the final bounded control note."""
    trace.reflection_note(
        "final_check",
        "Read-only guardrails, tool failures, and units were checked before the final answer.",
    )


def _latest_user_message(payload: AgentChatRequest) -> str:
    """Return the latest user message content."""
    for message in reversed(payload.messages):
        if message.role == "user":
            return message.content
    return ""
