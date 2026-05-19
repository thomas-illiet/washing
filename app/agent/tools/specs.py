"""Tool spec primitives used to build LangChain tools."""

from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, replace
from typing import Any

from pydantic import BaseModel

from app.agent.tools.context import AgentToolContext


ToolHandler = Callable[..., Awaitable[dict[str, Any]]]


@dataclass(frozen=True)
class AgentToolSpec:
    """Declarative definition for one internal agent tool."""

    name: str
    description: str
    args_schema: type[BaseModel]
    handler: Callable[..., Awaitable[dict[str, Any]]]
    category: str = "general"
    subcategory: str | None = None
    tags: tuple[str, ...] = ()

    @property
    def category_path(self) -> str:
        """Return the display path used for grouped tool metadata."""
        if self.subcategory is None:
            return self.category
        return f"{self.category}.{self.subcategory}"

    @property
    def langchain_tags(self) -> list[str]:
        """Return stable tags attached to the LangChain tool."""
        tags = [self.category, f"category:{self.category}"]
        if self.subcategory is not None:
            tags.extend(
                [
                    self.subcategory,
                    f"subcategory:{self.subcategory}",
                    f"category_path:{self.category_path}",
                ]
            )
        tags.extend(self.tags)
        return tags

    async def invoke(self, context: AgentToolContext, **kwargs: Any) -> dict[str, Any]:
        """Invoke the spec handler with a request context."""
        return await self.handler(context, **kwargs)


def categorize_specs(
    specs: Iterable[AgentToolSpec],
    *,
    category: str,
    subcategory: str | None = None,
) -> list[AgentToolSpec]:
    """Return specs marked with a category and optional subcategory."""
    return [replace(spec, category=category, subcategory=subcategory) for spec in specs]
