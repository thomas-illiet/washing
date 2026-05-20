"""LangChain StructuredTool registry for the Washing Machine agent."""

from collections.abc import Awaitable, Callable
from typing import Any

from langchain_core.tools import StructuredTool

from app.agent.config import AgentSettings
from app.agent.tools import application_tools, calculations, machine_tools, metadata, platforms, utilities
from app.agent.tools.context import AgentToolContext
from app.agent.tools.specs import AgentToolSpec, categorize_specs


def build_agent_tools(settings: AgentSettings, authorization: str | None) -> list[StructuredTool]:
    """Build request-scoped LangChain tools that call the product API directly."""
    context = AgentToolContext(settings=settings, authorization=authorization)
    return [_structured_tool(spec, context) for spec in agent_tool_specs()]


def agent_tool_specs() -> list[AgentToolSpec]:
    """Return every internal agent tool spec in a stable order."""
    return [
        *categorize_specs(metadata.specs(), category="metadata"),
        *categorize_specs(utilities.specs(), category="utilities"),
        *categorize_specs(platforms.specs(), category="platforms"),
        *categorize_specs(calculations.specs(), category="math"),
        *application_tools.specs(),
        *machine_tools.specs(),
    ]


def agent_tool_specs_by_category() -> dict[str, list[AgentToolSpec]]:
    """Return every internal agent tool spec grouped by top-level category."""
    grouped: dict[str, list[AgentToolSpec]] = {}
    for spec in agent_tool_specs():
        grouped.setdefault(spec.category, []).append(spec)
    return grouped


def _structured_tool(spec: AgentToolSpec, context: AgentToolContext) -> StructuredTool:
    """Bind one declarative tool spec to one request context."""
    coroutine = _bind(spec, context)
    return StructuredTool.from_function(
        coroutine=coroutine,
        name=spec.name,
        description=spec.description,
        args_schema=spec.args_schema,
        tags=spec.langchain_tags,
        metadata={
            "category": spec.category,
            "subcategory": spec.subcategory,
            "category_path": spec.category_path,
        },
    )


def _bind(spec: AgentToolSpec, context: AgentToolContext) -> Callable[..., Awaitable[dict[str, Any]]]:
    """Return the coroutine LangChain should call for one tool."""

    async def call(**kwargs: Any) -> dict[str, Any]:
        return await spec.invoke(context, **kwargs)

    call.__name__ = spec.name
    return call
