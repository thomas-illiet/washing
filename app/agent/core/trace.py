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

    def tool_note(self, name: str | None) -> None:
        """Record a tool call once."""
        if not name:
            return
        if any(tool.name == name for tool in self.tool_calls):
            return
        self.tool_calls.append(AgentToolCall(name=name))
