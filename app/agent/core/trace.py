"""Request-local trace and bounded public audit data."""

from dataclasses import dataclass, field

from app.agent.api.schemas import AgentReflection, AgentToolCall


@dataclass
class AgentTrace:
    """Request-local trace exposed in bounded response fields."""

    processing: list[str] = field(default_factory=list)
    reflection: list[AgentReflection] = field(default_factory=list)
    tool_calls: list[AgentToolCall] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def processing_note(self, message: str) -> None:
        """Record one processing event."""
        self.processing.append(message)

    def reflection_note(self, stage: str, message: str) -> None:
        """Record one public audit/reflection event."""
        self.reflection.append(AgentReflection(stage=stage, message=message))

    def tool_requested(
        self,
        name: str | None,
        *,
        call_id: str | None = None,
        arguments: dict[str, object] | None = None,
        category: str | None = None,
        category_path: str | None = None,
    ) -> AgentToolCall | None:
        """Record one requested tool call in call order."""
        if not name:
            return None
        existing = self._find_by_id(call_id)
        if existing is not None:
            existing.arguments = arguments or existing.arguments
            existing.category = category or existing.category
            existing.category_path = category_path or existing.category_path
            return existing

        tool_call = AgentToolCall(
            id=call_id,
            name=name,
            category=category,
            category_path=category_path,
            arguments=arguments or {},
        )
        self.tool_calls.append(tool_call)
        return tool_call

    def tool_result(
        self,
        *,
        call_id: str | None,
        name: str | None,
        status: str,
        message: str | None,
        result_summary: dict[str, object],
        error: str | None,
        category: str | None = None,
        category_path: str | None = None,
    ) -> AgentToolCall | None:
        """Attach a bounded result summary to a recorded tool call."""
        tool_call = self._find_by_id(call_id)
        if tool_call is None and name:
            tool_call = self._find_latest_pending_by_name(name)
        if tool_call is None:
            tool_call = self.tool_requested(
                name,
                call_id=call_id,
                category=category,
                category_path=category_path,
            )
        if tool_call is None:
            return None

        tool_call.status = status  # type: ignore[assignment]
        tool_call.message = message
        tool_call.result_summary = result_summary
        tool_call.error = error
        tool_call.category = category or tool_call.category
        tool_call.category_path = category_path or tool_call.category_path
        return tool_call

    def _find_by_id(self, call_id: str | None) -> AgentToolCall | None:
        if not call_id:
            return None
        for tool_call in self.tool_calls:
            if tool_call.id == call_id:
                return tool_call
        return None

    def _find_latest_pending_by_name(self, name: str) -> AgentToolCall | None:
        for tool_call in reversed(self.tool_calls):
            if tool_call.name == name and tool_call.status == "requested":
                return tool_call
        return None
