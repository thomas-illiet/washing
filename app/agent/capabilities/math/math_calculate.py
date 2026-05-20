"""Capability for deterministic math calculations."""

from __future__ import annotations

import ast
import math
import statistics
from collections.abc import Callable, Sequence
from typing import Any

from pydantic import Field, field_validator

from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import AgentToolInputError, envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


MAX_EXPRESSION_LENGTH = 500
MAX_VARIABLES = 50
MAX_VARIABLE_LIST_LENGTH = 1_000
MAX_AST_NODES = 200
MAX_LITERAL_LIST_LENGTH = 100

Number = int | float
MathValue = float | list[float]


class MathCalculateArgs(CapabilityArgs):
    """Arguments for math_calculate."""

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


async def math_calculate(
    context: AgentCapabilityContext,
    expression: str,
    variables: dict[str, Number | list[Number]] | None = None,
    precision: int = 6,
) -> dict[str, Any]:
    """Evaluate a bounded numeric expression."""
    _ = context

    async def load() -> dict[str, Any]:
        normalized_variables = _normalize_variables(variables or {})
        result = _evaluate_expression(expression, normalized_variables)
        rounded_result = round(result, precision)
        return {
            "expression": expression,
            "result": rounded_result,
            "precision": precision,
        }

    return await envelope("Calculation loaded.", load, tool_name="math_calculate")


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


def _evaluate_expression(expression: str, variables: dict[str, MathValue]) -> float:
    """Parse and evaluate a whitelisted numeric expression."""
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise AgentToolInputError("expression is not valid arithmetic syntax") from exc

    node_count = sum(1 for _node in ast.walk(tree))
    if node_count > MAX_AST_NODES:
        raise AgentToolInputError(f"expression is too complex; maximum AST node count is {MAX_AST_NODES}")

    result = _eval_node(tree.body, variables)
    if isinstance(result, list):
        raise AgentToolInputError("expression must produce a single numeric result")
    return _finite_number(result)


def _eval_node(node: ast.AST, variables: dict[str, MathValue]) -> MathValue:
    """Evaluate one whitelisted AST node."""
    if isinstance(node, ast.Constant):
        return _constant(node.value)
    if isinstance(node, ast.Name):
        return _name(node.id, variables)
    if isinstance(node, ast.List):
        if len(node.elts) > MAX_LITERAL_LIST_LENGTH:
            raise AgentToolInputError(f"lists cannot contain more than {MAX_LITERAL_LIST_LENGTH} values")
        values = [_eval_node(item, variables) for item in node.elts]
        if any(isinstance(value, list) for value in values):
            raise AgentToolInputError("nested lists are not supported")
        return [_finite_number(value) for value in values]
    if isinstance(node, ast.UnaryOp):
        return _eval_unary(node, variables)
    if isinstance(node, ast.BinOp):
        return _eval_binary(node, variables)
    if isinstance(node, ast.Call):
        return _eval_call(node, variables)

    raise AgentToolInputError(f"unsupported expression element: {type(node).__name__}")


def _constant(value: Any) -> float:
    """Return a finite numeric constant."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise AgentToolInputError("only numeric constants are supported")
    return _finite_number(value)


def _name(name: str, variables: dict[str, MathValue]) -> MathValue:
    """Resolve one variable name."""
    if name not in variables:
        raise AgentToolInputError(f"unknown variable: {name}")
    return variables[name]


def _eval_unary(node: ast.UnaryOp, variables: dict[str, MathValue]) -> float:
    """Evaluate a unary operator."""
    operand = _numeric_arg(_eval_node(node.operand, variables), "unary operator")
    if isinstance(node.op, ast.UAdd):
        return operand
    if isinstance(node.op, ast.USub):
        return _finite_number(-operand)
    raise AgentToolInputError(f"unsupported unary operator: {type(node.op).__name__}")


def _eval_binary(node: ast.BinOp, variables: dict[str, MathValue]) -> float:
    """Evaluate a binary operator."""
    left = _numeric_arg(_eval_node(node.left, variables), "binary operator")
    right = _numeric_arg(_eval_node(node.right, variables), "binary operator")
    operation = _binary_operations().get(type(node.op))
    if operation is None:
        raise AgentToolInputError(f"unsupported binary operator: {type(node.op).__name__}")
    try:
        return _finite_number(operation(left, right))
    except ZeroDivisionError as exc:
        raise AgentToolInputError("division by zero is not allowed") from exc
    except OverflowError as exc:
        raise AgentToolInputError("calculation overflowed") from exc


def _eval_call(node: ast.Call, variables: dict[str, MathValue]) -> float:
    """Evaluate an allowed function call."""
    if node.keywords:
        raise AgentToolInputError("function keyword arguments are not supported")
    if not isinstance(node.func, ast.Name):
        raise AgentToolInputError("only direct calls to allowed math functions are supported")

    name = node.func.id
    function = _allowed_functions().get(name)
    if function is None:
        raise AgentToolInputError(f"unsupported function: {name}")
    args = [_eval_node(arg, variables) for arg in node.args]
    try:
        return _finite_number(function(args))
    except AgentToolInputError:
        raise
    except OverflowError as exc:
        raise AgentToolInputError("calculation overflowed") from exc


def _normalize_variables(variables: dict[str, Number | list[Number]]) -> dict[str, MathValue]:
    """Normalize validated Pydantic variable inputs to floats."""
    normalized: dict[str, MathValue] = {}
    for name, value in variables.items():
        if isinstance(value, list):
            normalized[name] = [_finite_number(item) for item in value]
        else:
            normalized[name] = _finite_number(value)
    return normalized


def _finite_number(value: Any) -> float:
    """Return a finite float for one non-boolean number."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise AgentToolInputError("expected a numeric value")
    number = float(value)
    if not math.isfinite(number):
        raise AgentToolInputError("calculation produced a non-finite number")
    return number


def _numeric_arg(value: MathValue, context: str) -> float:
    """Return a scalar numeric argument."""
    if isinstance(value, list):
        raise AgentToolInputError(f"{context} expects a single numeric value")
    return _finite_number(value)


def _values_arg(value: MathValue, function_name: str) -> list[float]:
    """Return a non-empty list argument."""
    if not isinstance(value, list):
        raise AgentToolInputError(f"{function_name} expects a list of numbers")
    if not value:
        raise AgentToolInputError(f"{function_name} expects at least one value")
    return [_finite_number(item) for item in value]


def _binary_operations() -> dict[type[ast.operator], Callable[[float, float], float]]:
    """Return allowed binary operators."""
    return {
        ast.Add: lambda left, right: left + right,
        ast.Sub: lambda left, right: left - right,
        ast.Mult: lambda left, right: left * right,
        ast.Div: lambda left, right: left / right,
        ast.FloorDiv: lambda left, right: left // right,
        ast.Mod: lambda left, right: left % right,
        ast.Pow: lambda left, right: left**right,
    }


def _allowed_functions() -> dict[str, Callable[[Sequence[MathValue]], float]]:
    """Return allowed numeric helper functions."""
    return {
        "abs": _fn_abs,
        "round": _fn_round,
        "min": _fn_min,
        "max": _fn_max,
        "sum": _fn_sum,
        "count": _fn_count,
        "mean": _fn_mean,
        "median": _fn_median,
        "percentile": _fn_percentile,
    }


def _fn_abs(args: Sequence[MathValue]) -> float:
    """Return abs(number)."""
    _expect_arity("abs", args, 1)
    return abs(_numeric_arg(args[0], "abs"))


def _fn_round(args: Sequence[MathValue]) -> float:
    """Return round(number[, digits])."""
    if len(args) not in {1, 2}:
        raise AgentToolInputError("round expects one or two arguments")
    number = _numeric_arg(args[0], "round")
    digits = int(_numeric_arg(args[1], "round")) if len(args) == 2 else 0
    if digits < 0 or digits > 12:
        raise AgentToolInputError("round digits must be between 0 and 12")
    return float(round(number, digits))


def _fn_min(args: Sequence[MathValue]) -> float:
    """Return the minimum of a list or variadic numeric arguments."""
    values = _list_or_variadic("min", args)
    return min(values)


def _fn_max(args: Sequence[MathValue]) -> float:
    """Return the maximum of a list or variadic numeric arguments."""
    values = _list_or_variadic("max", args)
    return max(values)


def _fn_sum(args: Sequence[MathValue]) -> float:
    """Return sum(list)."""
    _expect_arity("sum", args, 1)
    return sum(_values_arg(args[0], "sum"))


def _fn_count(args: Sequence[MathValue]) -> float:
    """Return count(list)."""
    _expect_arity("count", args, 1)
    return float(len(_values_arg(args[0], "count")))


def _fn_mean(args: Sequence[MathValue]) -> float:
    """Return mean(list)."""
    _expect_arity("mean", args, 1)
    return statistics.fmean(_values_arg(args[0], "mean"))


def _fn_median(args: Sequence[MathValue]) -> float:
    """Return median(list)."""
    _expect_arity("median", args, 1)
    return float(statistics.median(_values_arg(args[0], "median")))


def _fn_percentile(args: Sequence[MathValue]) -> float:
    """Return a nearest-rank percentile from a list."""
    _expect_arity("percentile", args, 2)
    values = sorted(_values_arg(args[0], "percentile"))
    percentile = _numeric_arg(args[1], "percentile")
    if percentile < 0 or percentile > 100:
        raise AgentToolInputError("percentile must be between 0 and 100")
    if len(values) == 1:
        return values[0]
    index = (len(values) - 1) * (percentile / 100)
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return values[int(index)]
    weight = index - lower
    return values[lower] + (values[upper] - values[lower]) * weight


def _expect_arity(function_name: str, args: Sequence[MathValue], expected: int) -> None:
    """Validate exact function arity."""
    if len(args) != expected:
        raise AgentToolInputError(f"{function_name} expects {expected} argument(s)")


def _list_or_variadic(function_name: str, args: Sequence[MathValue]) -> list[float]:
    """Accept either one list argument or one or more scalar arguments."""
    if len(args) == 1 and isinstance(args[0], list):
        return _values_arg(args[0], function_name)
    if not args:
        raise AgentToolInputError(f"{function_name} expects at least one value")
    return [_numeric_arg(arg, function_name) for arg in args]


SPEC = AgentCapabilitySpec(
    name="math_calculate",
    description=(
        "Evaluate a safe arithmetic expression with optional numeric variables. "
        "Supports +, -, *, /, //, %, **, lists, abs, round, min, max, sum, count, mean, median, and percentile."
    ),
    args_schema=MathCalculateArgs,
    handler=math_calculate,
    category="math",
)
