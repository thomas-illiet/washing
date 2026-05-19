"""High-level agent orchestration service."""

from collections.abc import AsyncIterator
import logging

from fastapi import Request

from app.agent.api.schemas import AgentChatRequest, AgentChatResponse, AgentEvent, AgentStatus
from app.agent.api.sse import agent_event
from app.agent.config import AgentSettings
from app.agent.core.errors import classify_agent_execution_error
from app.agent.core.messages import (
    add_message_bound_warnings,
    bounded_agent_messages,
    extract_trace_from_result,
    extract_trace_from_stream_chunk,
    final_answer,
    text_from_stream_chunk,
)
from app.agent.core.policy import add_final_control, read_only_refusal
from app.agent.core.trace import AgentTrace
from app.agent.core.types import AgentRunner, AgentRunnerFactory, ProgressCallback
from app.agent.langchain.runner import LangChainAgentRunnerFactory


logger = logging.getLogger(__name__)


class AgentService:
    """High-level service that adds control, reflection, and transport behavior."""

    def __init__(self, settings: AgentSettings, runner_factory: AgentRunnerFactory | None = None) -> None:
        """Initialize the service."""
        self._settings = settings
        self._runner_factory = runner_factory or LangChainAgentRunnerFactory(settings)

    async def chat(self, payload: AgentChatRequest, request: Request | None = None) -> AgentChatResponse:
        """Execute one non-streaming agent request."""
        trace = self._new_trace(payload)
        refusal = read_only_refusal(payload, trace)
        if refusal is not None:
            return self._response("refused", refusal, trace, include_reflection=payload.include_reflection)

        try:
            runner = await self._build_runner(request, trace, None)
            result = await runner.ainvoke(
                {"messages": bounded_agent_messages(payload, self._settings)},
                config={"recursion_limit": self._settings.agent_recursion_limit},
            )
            extract_trace_from_result(result, trace)
            add_final_control(trace)
            return self._response("completed", final_answer(result), trace, payload.include_reflection)
        except Exception as exc:
            failure = classify_agent_execution_error(exc)
            logger.exception("Agent execution failed: %s", failure.warning)
            trace.warnings.extend(["agent_execution_failed", failure.warning])
            return self._response("failed", failure.message, trace, payload.include_reflection)

    async def stream(self, payload: AgentChatRequest, request: Request | None = None) -> AsyncIterator[AgentEvent]:
        """Stream processing, reflection, token, final, and error events."""
        trace = self._new_trace(payload)
        refusal = read_only_refusal(payload, trace)
        if refusal is not None:
            yield agent_event("reflection", {"stage": "control", "message": trace.reflection[-1].message})
            yield agent_event("final", self._response("refused", refusal, trace, payload.include_reflection).model_dump())
            return

        progress_events: list[str] = []

        async def progress(message: str) -> None:
            progress_events.append(message)

        try:
            if self._settings.agent_progress_enabled:
                yield agent_event("processing", {"message": self._processing(trace, "Preparing LangChain agent.")})
            else:
                self._processing(trace, "Preparing LangChain agent.")

            runner = await self._build_runner(request, trace, progress)
            if self._settings.agent_progress_enabled:
                for message in progress_events:
                    yield agent_event("processing", {"message": message})
            yield agent_event("reflection", {"stage": "control", "message": trace.reflection[-1].message})

            answer_parts: list[str] = []
            async for chunk in runner.astream(
                {"messages": bounded_agent_messages(payload, self._settings)},
                stream_mode="messages",
                config={"recursion_limit": self._settings.agent_recursion_limit},
            ):
                tool_count = len(trace.tool_calls)
                extract_trace_from_stream_chunk(chunk, trace)
                for tool_call in trace.tool_calls[tool_count:]:
                    yield agent_event("tool", tool_call.model_dump())

                text = text_from_stream_chunk(chunk)
                if text:
                    answer_parts.append(text)
                    yield agent_event("token", {"text": text})

            add_final_control(trace)
            message = "".join(answer_parts).strip()
            if not message:
                trace.warnings.append("stream_returned_no_tokens")
                message = "The agent completed without producing visible text."
            yield agent_event("final", self._response("completed", message, trace, payload.include_reflection).model_dump())
        except Exception as exc:
            failure = classify_agent_execution_error(exc)
            logger.exception("Agent stream execution failed: %s", failure.warning)
            trace.warnings.extend(["agent_execution_failed", failure.warning])
            yield agent_event("error", {"message": failure.message, "warnings": trace.warnings})

    async def _build_runner(
        self,
        request: Request | None,
        trace: AgentTrace,
        progress: ProgressCallback | None,
    ) -> AgentRunner:
        async def record_progress(message: str) -> None:
            trace.processing_note(message)
            if progress is not None:
                await progress(message)

        trace.reflection_note(
            "control",
            "Intent accepted as read-only; caller Authorization header will be forwarded when present.",
        )
        return await self._runner_factory.create(self._authorization(request), record_progress)

    def _new_trace(self, payload: AgentChatRequest) -> AgentTrace:
        trace = AgentTrace()
        trace.processing_note("Received agent request.")
        add_message_bound_warnings(payload, self._settings, trace)
        return trace

    def _response(
        self,
        status: AgentStatus,
        message: str,
        trace: AgentTrace,
        include_reflection: bool,
    ) -> AgentChatResponse:
        return AgentChatResponse(
            status=status,
            message=message,
            tool_calls=trace.tool_calls,
            processing=trace.processing,
            reflection=trace.reflection if include_reflection and self._settings.agent_reflection_enabled else [],
            warnings=trace.warnings,
        )

    def _processing(self, trace: AgentTrace, message: str) -> str:
        trace.processing_note(message)
        return message

    def _authorization(self, request: Request | None) -> str | None:
        if request is None:
            return None
        return request.headers.get("authorization")
