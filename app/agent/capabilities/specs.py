"""Capability spec primitives used to build LangChain tools."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from app.agent.capabilities.context import AgentCapabilityContext


CapabilityHandler = Callable[..., Awaitable[dict[str, Any]]]


@dataclass(frozen=True)
class AgentCapabilitySpec:
    """Declarative definition for one internal agent capability."""

    name: str
    description: str
    args_schema: type[BaseModel]
    handler: CapabilityHandler
    category: str = "general"
    subcategory: str | None = None
    tags: tuple[str, ...] = ()

    @property
    def category_path(self) -> str:
        """Return the display path used for grouped capability metadata."""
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

    async def invoke(self, context: AgentCapabilityContext, **kwargs: Any) -> dict[str, Any]:
        """Invoke the spec handler with a request context."""
        return await self.handler(context, **kwargs)
