from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
import re
import tomllib


TOML_BLOCK_PATTERN = re.compile(r"```toml\s+(.*?)```", re.DOTALL | re.IGNORECASE)


@dataclass(slots=True)
class StrategyFilter:
    feature: str
    operator: str
    value: float | None = None
    rhs_feature: str | None = None


@dataclass(slots=True)
class StrategyScoreTerm:
    feature: str
    transform: str
    weight: float


@dataclass(slots=True)
class StrategySpec:
    name: str
    description: str
    portfolio_size: int
    holding_days: int
    entry_frequency: str
    min_vintages: int
    min_market_cap_inr: float
    min_adv_inr: float
    adv_feature: str
    filters: list[StrategyFilter]
    score_terms: list[StrategyScoreTerm]


def clone_strategy_spec(strategy: StrategySpec) -> StrategySpec:
    return StrategySpec(
        name=strategy.name,
        description=strategy.description,
        portfolio_size=strategy.portfolio_size,
        holding_days=strategy.holding_days,
        entry_frequency=strategy.entry_frequency,
        min_vintages=strategy.min_vintages,
        min_market_cap_inr=strategy.min_market_cap_inr,
        min_adv_inr=strategy.min_adv_inr,
        adv_feature=strategy.adv_feature,
        filters=[replace(item) for item in strategy.filters],
        score_terms=[replace(item) for item in strategy.score_terms],
    )


def strategy_complexity(strategy: StrategySpec) -> int:
    return len(strategy.filters) + len(strategy.score_terms)


def load_strategy_spec(path: Path) -> StrategySpec:
    text = path.read_text(encoding="utf-8")
    match = TOML_BLOCK_PATTERN.search(text)
    if not match:
        raise ValueError(f"No TOML strategy block found in {path}")
    parsed = tomllib.loads(match.group(1))
    strategy = parsed["strategy"]
    universe = parsed["universe"]
    filters = [
        StrategyFilter(
            feature=item["feature"],
            operator=item["operator"],
            value=item.get("value"),
            rhs_feature=item.get("rhs_feature"),
        )
        for item in parsed.get("filters", [])
    ]
    score_terms = [
        StrategyScoreTerm(
            feature=item["feature"],
            transform=item.get("transform", "none"),
            weight=float(item.get("weight", 1.0)),
        )
        for item in parsed.get("score", [])
    ]
    if not score_terms:
        raise ValueError("Strategy must define at least one score term.")
    return StrategySpec(
        name=strategy["name"],
        description=strategy.get("description", ""),
        portfolio_size=int(strategy.get("portfolio_size", 10)),
        holding_days=int(strategy.get("holding_days", 30)),
        entry_frequency=str(strategy.get("entry_frequency", "M")),
        min_vintages=int(strategy.get("min_vintages", 50)),
        min_market_cap_inr=float(universe.get("min_market_cap_inr", 0.0)),
        min_adv_inr=float(universe.get("min_adv_inr", 0.0)),
        adv_feature=str(universe.get("adv_feature", "adv_20")),
        filters=filters,
        score_terms=score_terms,
    )


def render_strategy_markdown(strategy: StrategySpec) -> str:
    lines = [
        "# Strategy Spec",
        "",
        "The strategy definition lives in the TOML block below. The short-term engine reads only this block.",
        "",
        "```toml",
        "[strategy]",
        f'name = "{strategy.name}"',
        f'description = "{_escape_toml_string(strategy.description)}"',
        f"portfolio_size = {strategy.portfolio_size}",
        f"holding_days = {strategy.holding_days}",
        f'entry_frequency = "{strategy.entry_frequency}"',
        f"min_vintages = {strategy.min_vintages}",
        "",
        "[universe]",
        f"min_market_cap_inr = {strategy.min_market_cap_inr:.1f}",
        f"min_adv_inr = {strategy.min_adv_inr:.1f}",
        f'adv_feature = "{strategy.adv_feature}"',
    ]
    for item in strategy.filters:
        lines.extend(
            [
                "",
                "[[filters]]",
                f'feature = "{item.feature}"',
                f'operator = "{item.operator}"',
            ]
        )
        if item.rhs_feature is not None:
            lines.append(f'rhs_feature = "{item.rhs_feature}"')
        elif item.value is not None:
            lines.append(f"value = {float(item.value):.6f}")
    for item in strategy.score_terms:
        lines.extend(
            [
                "",
                "[[score]]",
                f'feature = "{item.feature}"',
                f'transform = "{item.transform}"',
                f"weight = {float(item.weight):.6f}",
            ]
        )
    lines.extend(["```", ""])
    return "\n".join(lines)


def write_strategy_spec(path: Path, strategy: StrategySpec) -> None:
    path.write_text(render_strategy_markdown(strategy), encoding="utf-8")


def _escape_toml_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')
