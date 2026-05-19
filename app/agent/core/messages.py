"""Message conversion and LangChain output extraction."""

from typing import Any

from app.agent.api.schemas import AgentChatRequest
from app.agent.config import AgentSettings
from app.agent.core.trace import AgentTrace


def bounded_agent_messages(payload: AgentChatRequest, settings: AgentSettings) -> list[dict[str, str]]:
    """Convert public request messages into bounded LangChain message dictionaries."""
    selected = payload.messages[-settings.agent_max_messages :]
    return [
        {
            "role": message.role,
            "content": message.content[: settings.agent_max_message_chars],
        }
        for message in selected
    ]


def add_message_bound_warnings(payload: AgentChatRequest, settings: AgentSettings, trace: AgentTrace) -> None:
    """Record public warnings for truncated message history/content."""
    if len(payload.messages) > settings.agent_max_messages:
        trace.warnings.append("message_history_truncated")
    if any(len(message.content) > settings.agent_max_message_chars for message in payload.messages):
        trace.warnings.append("message_content_truncated")


def extract_trace_from_result(result: Any, trace: AgentTrace) -> None:
    """Collect public tool-call metadata from a non-streaming LangChain result."""
    messages = result.get("messages", []) if isinstance(result, dict) else []
    for message in messages:
        for tool_call in getattr(message, "tool_calls", []) or []:
            if isinstance(tool_call, dict):
                trace.tool_note(tool_call.get("name"))
        tool_name = getattr(message, "name", None)
        if tool_name and message.__class__.__name__.lower().startswith("tool"):
            trace.tool_note(tool_name)


def extract_trace_from_stream_chunk(chunk: Any, trace: AgentTrace) -> None:
    """Collect public tool-call metadata from a LangChain stream chunk."""
    if isinstance(chunk, tuple) and chunk:
        message = chunk[0]
    elif isinstance(chunk, dict):
        message = chunk.get("messages") or chunk.get("message")
    else:
        message = None
    if message is None:
        return
    for tool_call in getattr(message, "tool_calls", []) or []:
        if isinstance(tool_call, dict):
            trace.tool_note(tool_call.get("name"))


def final_answer(result: Any) -> str:
    """Extract the final visible assistant text from a LangChain result."""
    messages = result.get("messages", []) if isinstance(result, dict) else []
    if messages:
        text = message_text(messages[-1])
        if text:
            return text
    return str(result)


def text_from_stream_chunk(chunk: Any) -> str:
    """Extract visible assistant token text from a LangChain stream chunk."""
    if isinstance(chunk, tuple) and chunk:
        metadata = chunk[1] if len(chunk) > 1 and isinstance(chunk[1], dict) else {}
        if metadata.get("langgraph_node") not in {None, "model", "agent"}:
            return ""
        return message_text(chunk[0])
    return ""


def message_text(message: Any) -> str:
    """Extract text from common LangChain message shapes."""
    text_attr = getattr(message, "text", None)
    if isinstance(text_attr, str):
        return text_attr
    if callable(text_attr):
        text = text_attr()
        if isinstance(text, str):
            return text

    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return "".join(parts)
    return ""
