"""HTTP contracts for the Washing Machine agent service."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
AgentMessageRole = Literal["user", "assistant"]
AgentStatus = Literal["completed", "failed", "refused"]
AgentEventType = Literal["processing", "reflection", "tool", "token", "final", "error"]


class AgentModel(BaseModel):
    """Base model for strict public contracts."""

    model_config = ConfigDict(extra="forbid")


class AgentMessage(AgentModel):
    """One chat message accepted by the agent service."""

    role: AgentMessageRole
    content: NonEmptyStr


class AgentChatRequest(AgentModel):
    """Chat request for the agent."""

    messages: list[AgentMessage] = Field(min_length=1)
    include_reflection: bool = True

    @field_validator("messages")
    @classmethod
    def reject_unsupported_history(cls, value: list[AgentMessage]) -> list[AgentMessage]:
        """Require at least one user message so intent is grounded."""
        if not any(message.role == "user" for message in value):
            raise ValueError("at least one user message is required")
        return value


class AgentToolCall(AgentModel):
    """A bounded public view of one tool the agent used."""

    id: str | None = None
    name: str
    category: str | None = None
    category_path: str | None = None
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: Literal["requested", "success", "failed", "unknown"] = "requested"
    message: str | None = None
    result_summary: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class AgentReflection(AgentModel):
    """Controlled reflection/audit note, not raw chain-of-thought."""

    stage: str
    message: str


class AgentChatResponse(AgentModel):
    """Final response returned by the non-streaming endpoint."""

    status: AgentStatus
    message: str
    tool_calls: list[AgentToolCall] = Field(default_factory=list)
    processing: list[str] = Field(default_factory=list)
    reflection: list[AgentReflection] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class AgentEvent(AgentModel):
    """Server-sent event payload."""

    type: AgentEventType
    data: dict[str, Any]
