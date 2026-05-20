"""Math LangChain tool argument schemas."""

from __future__ import annotations

import math
from typing import Any

from pydantic import Field, field_validator

from app.agent.tools.args.common import ToolArgs


MAX_EXPRESSION_LENGTH = 500
MAX_VARIABLES = 50
MAX_VARIABLE_LIST_LENGTH = 1_000


class MathCalculateArgs(ToolArgs):
    """Arguments for deterministic math calculations."""

    expression: str = Field(
        min_length=1,
        max_length=MAX_EXPRESSION_LENGTH,
        description="Short arithmetic expression to evaluate, such as '(4096 / 1024) * 1.15' or 'mean(values)'.",
    )
    variables: dict[str, float | list[float]] = Field(
        default_factory=dict,
        description="Optional numeric variables referenced by expression. Values may be numbers or lists of numbers.",
    )
    precision: int = Field(default=6, ge=0, le=12, description="Decimal places used to round the final result.")

    @field_validator("expression")
    @classmethod
    def validate_expression(cls, expression: str) -> str:
        """Reject empty expressions after trimming whitespace."""
        stripped = expression.strip()
        if not stripped:
            raise ValueError("expression must not be blank")
        return stripped

    @field_validator("variables", mode="before")
    @classmethod
    def validate_variables(cls, variables: Any) -> Any:
        """Reject unsafe variable names and non-finite numeric values before coercion."""
        if variables is None:
            return {}
        if not isinstance(variables, dict):
            raise ValueError("variables must be an object")
        if len(variables) > MAX_VARIABLES:
            raise ValueError(f"variables cannot contain more than {MAX_VARIABLES} entries")

        for name, value in variables.items():
            if not isinstance(name, str) or not name.isidentifier() or name.startswith("__"):
                raise ValueError("variable names must be safe Python-style identifiers")
            _validate_variable_value(name, value)
        return variables


def _validate_variable_value(name: str, value: Any) -> None:
    """Validate one math variable value."""
    if isinstance(value, list):
        if len(value) > MAX_VARIABLE_LIST_LENGTH:
            raise ValueError(f"variable {name!r} cannot contain more than {MAX_VARIABLE_LIST_LENGTH} values")
        for item in value:
            _validate_number(name, item)
        return

    _validate_number(name, value)


def _validate_number(name: str, value: Any) -> None:
    """Validate one finite non-boolean number."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"variable {name!r} must contain only numbers")
    if not math.isfinite(float(value)):
        raise ValueError(f"variable {name!r} must contain only finite numbers")
