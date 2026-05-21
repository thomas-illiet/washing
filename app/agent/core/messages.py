"""Message conversion and LangChain output extraction."""

from typing import Any

from app.agent.api.schemas import AgentChatRequest
from app.agent.config import AgentSettings
from app.agent.core.trace import AgentTrace
from app.agent.core.tool_trace import normalize_tool_arguments, summarize_tool_result, tool_metadata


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
        extract_trace_from_message(message, trace)


def extract_trace_from_stream_chunk(chunk: Any, trace: AgentTrace) -> None:
    """Collect public tool-call metadata from a LangChain stream chunk."""
    message = message_from_stream_chunk(chunk)
    if message is None:
        return
    extract_trace_from_message(message, trace)


def extract_trace_from_message(message: Any, trace: AgentTrace) -> None:
    """Collect requested tool calls and bounded tool results from one message."""
    for tool_call in getattr(message, "tool_calls", []) or []:
        name = _tool_call_name(tool_call)
        metadata = tool_metadata(name)
        trace.tool_requested(
            name,
            call_id=_tool_call_id(tool_call),
            arguments=normalize_tool_arguments(_tool_call_arguments(tool_call)),
            category=metadata["category"],
            category_path=metadata["category_path"],
        )

    if not _is_tool_result_message(message):
        return

    name = _safe_text(getattr(message, "name", None))
    call_id = _safe_text(getattr(message, "tool_call_id", None))
    status, result_message, result_summary, error = summarize_tool_result(getattr(message, "content", None))
    metadata = tool_metadata(name)
    trace.tool_result(
        call_id=call_id,
        name=name,
        status=status,
        message=result_message,
        result_summary=result_summary,
        error=error,
        category=metadata["category"],
        category_path=metadata["category_path"],
    )


def message_from_stream_chunk(chunk: Any) -> Any:
    """Return the LangChain message object from common stream chunk shapes."""
    if isinstance(chunk, tuple) and chunk:
        return chunk[0]
    if isinstance(chunk, dict):
        return chunk.get("messages") or chunk.get("message")
    return None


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


def _tool_call_name(tool_call: Any) -> str | None:
    function = _tool_call_value(tool_call, "function")
    if isinstance(function, dict):
        return _safe_text(function.get("name"))
    return _safe_text(_tool_call_value(tool_call, "name"))


def _tool_call_id(tool_call: Any) -> str | None:
    return _safe_text(_tool_call_value(tool_call, "id") or _tool_call_value(tool_call, "tool_call_id"))


def _tool_call_arguments(tool_call: Any) -> Any:
    function = _tool_call_value(tool_call, "function")
    if isinstance(function, dict) and "arguments" in function:
        return function.get("arguments")
    return _tool_call_value(tool_call, "args") or _tool_call_value(tool_call, "arguments")


def _tool_call_value(tool_call: Any, key: str) -> Any:
    if isinstance(tool_call, dict):
        return tool_call.get(key)
    return getattr(tool_call, key, None)


def _is_tool_result_message(message: Any) -> bool:
    message_type = getattr(message, "type", None)
    class_name = message.__class__.__name__.lower()
    return message_type == "tool" or class_name.startswith("tool")


def _safe_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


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
