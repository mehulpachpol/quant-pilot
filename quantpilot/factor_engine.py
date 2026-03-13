from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


def _cross_section_rank(series: pd.Series) -> pd.Series:
    return series.groupby(level="date", observed=True).rank(pct=True)


def _cross_section_zscore(series: pd.Series) -> pd.Series:
    grouped = series.groupby(level="date", observed=True)
    mean = grouped.transform("mean")
    std = grouped.transform("std").replace(0, np.nan)
    return (series - mean) / std


def _group_by_symbol(series: pd.Series):
    return series.groupby(level="symbol", observed=True)


def _signed_log(series: pd.Series) -> pd.Series:
    return np.sign(series) * np.log1p(np.abs(series))


def _safe_binary_divide(left: pd.Series, right: pd.Series) -> pd.Series:
    return left / right.replace(0, np.nan)


class Expression:
    def evaluate(self, panel: pd.DataFrame) -> pd.Series:
        raise NotImplementedError

    def complexity(self) -> int:
        raise NotImplementedError

    def to_string(self) -> str:
        raise NotImplementedError

    def __str__(self) -> str:
        return self.to_string()


@dataclass(frozen=True, slots=True)
class VariableExpression(Expression):
    name: str

    def evaluate(self, panel: pd.DataFrame) -> pd.Series:
        return panel[self.name].astype(float)

    def complexity(self) -> int:
        return 1

    def to_string(self) -> str:
        return self.name


@dataclass(frozen=True, slots=True)
class UnaryExpression(Expression):
    operator: str
    operand: Expression

    def evaluate(self, panel: pd.DataFrame) -> pd.Series:
        series = self.operand.evaluate(panel)
        if self.operator == "rank":
            return _cross_section_rank(series)
        if self.operator == "zscore":
            return _cross_section_zscore(series)
        if self.operator == "log":
            return _signed_log(series)
        if self.operator == "abs":
            return series.abs()
        raise ValueError(f"Unsupported unary operator: {self.operator}")

    def complexity(self) -> int:
        return 1 + self.operand.complexity()

    def to_string(self) -> str:
        return f"{self.operator}({self.operand.to_string()})"


@dataclass(frozen=True, slots=True)
class BinaryExpression(Expression):
    operator: str
    left: Expression
    right: Expression

    def evaluate(self, panel: pd.DataFrame) -> pd.Series:
        left_value = self.left.evaluate(panel)
        right_value = self.right.evaluate(panel)
        if self.operator == "+":
            return left_value + right_value
        if self.operator == "-":
            return left_value - right_value
        if self.operator == "*":
            return left_value * right_value
        if self.operator == "/":
            return _safe_binary_divide(left_value, right_value)
        raise ValueError(f"Unsupported binary operator: {self.operator}")

    def complexity(self) -> int:
        return 1 + self.left.complexity() + self.right.complexity()

    def to_string(self) -> str:
        return f"({self.left.to_string()} {self.operator} {self.right.to_string()})"


@dataclass(frozen=True, slots=True)
class TimeExpression(Expression):
    operator: str
    operand: Expression
    window: int

    def evaluate(self, panel: pd.DataFrame) -> pd.Series:
        series = self.operand.evaluate(panel)
        grouped = _group_by_symbol(series)
        if self.operator == "growth":
            periods = max(1, self.window * 4)
            return grouped.transform(lambda s: s / s.shift(periods) - 1.0)
        if self.operator == "delta":
            periods = max(1, self.window * 4)
            return grouped.transform(lambda s: s - s.shift(periods))
        if self.operator == "moving_average":
            periods = max(1, int(np.ceil(self.window / 3)))
            return grouped.transform(
                lambda s: s.rolling(periods, min_periods=max(1, periods // 2)).mean()
            )
        raise ValueError(f"Unsupported time operator: {self.operator}")

    def complexity(self) -> int:
        return 1 + self.operand.complexity()

    def to_string(self) -> str:
        return f"{self.operator}({self.operand.to_string()}, {self.window})"


@dataclass(frozen=True, slots=True)
class CompositeExpression(Expression):
    expressions: tuple[Expression, ...]
    aggregator: str = "product"

    def evaluate(self, panel: pd.DataFrame) -> pd.Series:
        evaluated = [_cross_section_zscore(expr.evaluate(panel)) for expr in self.expressions]
        if not evaluated:
            raise ValueError("CompositeExpression requires at least one expression")
        if self.aggregator == "sum":
            combined = evaluated[0]
            for component in evaluated[1:]:
                combined = combined + component
            return _cross_section_rank(combined)
        if self.aggregator == "product":
            combined = evaluated[0]
            for component in evaluated[1:]:
                combined = combined * component
            return _cross_section_rank(combined)
        raise ValueError(f"Unsupported composite aggregator: {self.aggregator}")

    def complexity(self) -> int:
        return sum(expr.complexity() for expr in self.expressions) + max(
            len(self.expressions) - 1,
            0,
        )

    def to_string(self) -> str:
        joined = ", ".join(expr.to_string() for expr in self.expressions)
        return f"{self.aggregator}({joined})"


def ensure_ranked(expression: Expression) -> Expression:
    if isinstance(expression, UnaryExpression) and expression.operator in {"rank", "zscore"}:
        return expression
    if isinstance(expression, CompositeExpression):
        return expression
    return UnaryExpression("rank", expression)
