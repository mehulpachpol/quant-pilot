from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np

from quantpilot.factor_engine import (
    BinaryExpression,
    CompositeExpression,
    Expression,
    TimeExpression,
    UnaryExpression,
    VariableExpression,
    ensure_ranked,
)


UNARY_OPERATORS = ("rank", "zscore", "log", "abs")
BINARY_OPERATORS = ("+", "-", "*", "/")
TIME_OPERATORS = ("growth", "delta", "moving_average")


@dataclass(slots=True)
class FactorGenerator:
    variables: list[str]
    max_depth: int
    seed: int
    rng: np.random.Generator = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(self.seed)

    def generate(self, depth: int | None = None) -> Expression:
        target_depth = self.max_depth if depth is None else depth
        expression = self._generate_expression(target_depth)
        return ensure_ranked(expression)

    def mutate(self, expression: Expression) -> Expression:
        choice = self.rng.choice(["wrap_unary", "wrap_time", "binary_attach", "fresh"])
        if choice == "wrap_unary":
            operator = str(self.rng.choice(UNARY_OPERATORS))
            return ensure_ranked(UnaryExpression(operator, expression))
        if choice == "wrap_time":
            operator = str(self.rng.choice(TIME_OPERATORS))
            window = int(self.rng.choice([1, 2, 3, 6, 12]))
            return ensure_ranked(TimeExpression(operator, expression, window))
        if choice == "binary_attach":
            sibling = self._generate_expression(max(1, self.max_depth - 1))
            operator = str(self.rng.choice(BINARY_OPERATORS))
            return ensure_ranked(BinaryExpression(operator, expression, sibling))
        return self.generate()

    def combine(self, left: Expression, right: Expression) -> Expression:
        if self.rng.random() < 0.5:
            operator = str(self.rng.choice(BINARY_OPERATORS))
            return ensure_ranked(BinaryExpression(operator, left, right))
        aggregator = "product" if self.rng.random() < 0.6 else "sum"
        return CompositeExpression((left, right), aggregator=aggregator)

    def generate_combinations(
        self,
        expressions: list[Expression],
        max_terms: int,
    ) -> list[Expression]:
        combined: list[Expression] = []
        upper = min(max_terms, len(expressions))
        for size in range(2, upper + 1):
            for subset in combinations(expressions, size):
                aggregator = "product" if self.rng.random() < 0.7 else "sum"
                combined.append(CompositeExpression(tuple(subset), aggregator=aggregator))
        self.rng.shuffle(combined)
        return combined

    def _generate_expression(self, depth: int) -> Expression:
        if depth <= 1 or self.rng.random() < 0.28:
            variable = str(self.rng.choice(self.variables))
            return VariableExpression(variable)

        branch = str(self.rng.choice(["unary", "binary", "time"]))
        if branch == "unary":
            operator = str(self.rng.choice(UNARY_OPERATORS))
            return UnaryExpression(operator, self._generate_expression(depth - 1))
        if branch == "time":
            operator = str(self.rng.choice(TIME_OPERATORS))
            window = int(self.rng.choice([1, 2, 3, 6, 12]))
            return TimeExpression(operator, self._generate_expression(depth - 1), window)
        operator = str(self.rng.choice(BINARY_OPERATORS))
        left = self._generate_expression(depth - 1)
        right = self._generate_expression(depth - 1)
        return BinaryExpression(operator, left, right)
