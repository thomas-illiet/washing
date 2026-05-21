"""High-level agent orchestration service."""

import asyncio
from collections.abc import AsyncIterator
import logging
from time import perf_counter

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
from internal.infra.observability import finish_agent_chat_request, start_agent_chat_request


logger = logging.getLogger(__name__)


class AgentService:
    """High-level service that adds control, reflection, and transport behavior."""

    def __init__(self, settings: AgentSettings, runner_factory: AgentRunnerFactory | None = None) -> None:
        """Initialize the service."""
        self._settings = settings
        self._runner_factory = runner_factory or LangChainAgentRunnerFactory(settings)

    async def chat(self, payload: AgentChatRequest, request: Request | None = None) -> AgentChatResponse:
        """Execute one non-streaming agent request."""
        mode = "chat"
        started_at = perf_counter()
        status = "failed"
        failure_category = "agent_runtime_error"
        trace: AgentTrace | None = None
        start_agent_chat_request(mode)
        logger.info(
            "agent_chat_started mode=%s message_count=%s include_reflection=%s",
            mode,
            len(payload.messages),
            payload.include_reflection,
        )

        try:
            trace = self._new_trace(payload)
            logger.debug(
                "agent_chat_trace_initialized mode=%s processing_count=%s warning_count=%s",
                mode,
                len(trace.processing),
                len(trace.warnings),
            )
            refusal = read_only_refusal(payload, trace)
            if refusal is not None:
                status = "refused"
                failure_category = "read_only_refusal"
                logger.warning("agent_chat_refused mode=%s reason=read_only_intent", mode)
                return self._response("refused", refusal, trace, include_reflection=payload.include_reflection)

            runner = await self._build_runner(request, trace, None)
            result = await runner.ainvoke(
                {"messages": bounded_agent_messages(payload, self._settings)},
                config={"recursion_limit": self._settings.agent_recursion_limit},
            )
            extract_trace_from_result(result, trace)
            add_final_control(trace)
            status = "completed"
            failure_category = "none"
            return self._response("completed", final_answer(result), trace, payload.include_reflection)
        except Exception as exc:
            failure = classify_agent_execution_error(exc)
            failure_category = failure.category
            logger.exception(
                "agent_chat_failed mode=%s failure_category=%s warning=%s",
                mode,
                failure_category,
                failure.warning,
            )
            if trace is None:
                trace = AgentTrace()
            trace.warnings.extend(["agent_execution_failed", failure.warning])
            return self._response("failed", failure.message, trace, payload.include_reflection)
        finally:
            duration_seconds = perf_counter() - started_at
            finish_agent_chat_request(mode, status, failure_category, duration_seconds)
            logger.info(
                (
                    "agent_chat_finished mode=%s status=%s failure_category=%s duration_seconds=%.6f "
                    "tool_count=%s warning_count=%s"
                ),
                mode,
                status,
                failure_category,
                duration_seconds,
                len(trace.tool_calls) if trace is not None else 0,
                len(trace.warnings) if trace is not None else 0,
            )

    async def stream(self, payload: AgentChatRequest, request: Request | None = None) -> AsyncIterator[AgentEvent]:
        """Stream processing, reflection, token, final, and error events."""
        mode = "stream"
        started_at = perf_counter()
        status = "failed"
        failure_category = "agent_runtime_error"
        trace: AgentTrace | None = None
        token_events = 0
        start_agent_chat_request(mode)
        logger.info(
            "agent_chat_started mode=%s message_count=%s include_reflection=%s",
            mode,
            len(payload.messages),
            payload.include_reflection,
        )

        try:
            trace = self._new_trace(payload)
            logger.debug(
                "agent_chat_trace_initialized mode=%s processing_count=%s warning_count=%s",
                mode,
                len(trace.processing),
                len(trace.warnings),
            )
            refusal = read_only_refusal(payload, trace)
            if refusal is not None:
                status = "refused"
                failure_category = "read_only_refusal"
                logger.warning("agent_chat_refused mode=%s reason=read_only_intent", mode)
                yield agent_event("reflection", {"stage": "control", "message": trace.reflection[-1].message})
                yield agent_event(
                    "final",
                    self._response("refused", refusal, trace, payload.include_reflection).model_dump(),
                )
                return

            progress_events: list[str] = []

            async def progress(message: str) -> None:
                progress_events.append(message)

            if self._settings.agent_progress_enabled:
                yield agent_event("processing", {"message": self._processing(trace, "Preparing LangChain agent.")})
            else:
                self._processing(trace, "Preparing LangChain agent.")

            runner = await self._build_runner(request, trace, progress)
            if self._settings.agent_progress_enabled:
                logger.debug("agent_stream_progress_replay count=%s", len(progress_events))
                for message in progress_events:
                    yield agent_event("processing", {"message": message})
            yield agent_event("reflection", {"stage": "control", "message": trace.reflection[-1].message})

            answer_parts: list[str] = []
            async for chunk in runner.astream(
                {"messages": bounded_agent_messages(payload, self._settings)},
                stream_mode="messages",
                config={"recursion_limit": self._settings.agent_recursion_limit},
            ):
                tool_snapshots = self._tool_snapshots(trace)
                extract_trace_from_stream_chunk(chunk, trace)
                for tool_call in self._changed_tool_payloads(tool_snapshots, trace):
                    yield agent_event("tool", tool_call)

                text = text_from_stream_chunk(chunk)
                if text:
                    answer_parts.append(text)
                    token_events += 1
                    yield agent_event("token", {"text": text})

            add_final_control(trace)
            message = "".join(answer_parts).strip()
            if not message:
                trace.warnings.append("stream_returned_no_tokens")
                message = "The agent completed without producing visible text."
            status = "completed"
            failure_category = "none"
            yield agent_event(
                "final",
                self._response("completed", message, trace, payload.include_reflection).model_dump(),
            )
        except (asyncio.CancelledError, GeneratorExit):
            status = "failed"
            failure_category = "cancelled"
            logger.warning("agent_chat_cancelled mode=%s token_events=%s", mode, token_events)
            raise
        except Exception as exc:
            failure = classify_agent_execution_error(exc)
            failure_category = failure.category
            logger.exception(
                "agent_chat_failed mode=%s failure_category=%s warning=%s",
                mode,
                failure_category,
                failure.warning,
            )
            if trace is None:
                trace = AgentTrace()
            trace.warnings.extend(["agent_execution_failed", failure.warning])
            yield agent_event("error", {"message": failure.message, "warnings": trace.warnings})
        finally:
            duration_seconds = perf_counter() - started_at
            finish_agent_chat_request(mode, status, failure_category, duration_seconds)
            logger.info(
                (
                    "agent_chat_finished mode=%s status=%s failure_category=%s duration_seconds=%.6f "
                    "tool_count=%s warning_count=%s token_events=%s"
                ),
                mode,
                status,
                failure_category,
                duration_seconds,
                len(trace.tool_calls) if trace is not None else 0,
                len(trace.warnings) if trace is not None else 0,
                token_events,
            )

    async def _build_runner(
        self,
        request: Request | None,
        trace: AgentTrace,
        progress: ProgressCallback | None,
    ) -> AgentRunner:
        async def record_progress(message: str) -> None:
            trace.processing_note(message)
            logger.debug("agent_progress_recorded message_length=%s", len(message))
            if progress is not None:
                await progress(message)

        logger.debug(
            "agent_runner_build_started authorization_present=%s progress_callback=%s",
            self._authorization(request) is not None,
            progress is not None,
        )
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

    def _tool_snapshots(self, trace: AgentTrace) -> list[dict[str, object]]:
        return [tool_call.model_dump(mode="json") for tool_call in trace.tool_calls]

    def _changed_tool_payloads(
        self,
        before: list[dict[str, object]],
        trace: AgentTrace,
    ) -> list[dict[str, object]]:
        after = self._tool_snapshots(trace)
        return [payload for index, payload in enumerate(after) if index >= len(before) or payload != before[index]]
