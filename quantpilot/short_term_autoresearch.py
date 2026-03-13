from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import time

import numpy as np

from quantpilot.config import ResearchConfig
from quantpilot.data_loader import load_daily_market_data
from quantpilot.short_term_backtester import ShortTermBacktestResult, run_short_term_backtest
from quantpilot.short_term_features import ShortTermFeatureBundle, build_short_term_feature_bundle
from quantpilot.short_term_research import (
    ShortTermRunArtifacts,
    append_short_term_failure_log,
    append_short_term_logs,
    export_short_term_outputs,
    load_results_history,
)
from quantpilot.short_term_strategy import (
    StrategyFilter,
    StrategyScoreTerm,
    StrategySpec,
    clone_strategy_spec,
    load_strategy_spec,
    strategy_complexity,
    write_strategy_spec,
)


SCORE_FEATURES = (
    "momentum_5",
    "momentum_10",
    "momentum_20",
    "momentum_63",
    "momentum_120",
    "momentum_252",
    "relative_volume_20",
    "volume_acceleration_10",
    "traded_value_ratio_20",
    "positive_day_ratio_20",
    "price_vs_ma_20",
    "price_vs_ma_50",
    "price_vs_ma_200",
    "distance_to_63d_high",
    "distance_to_126d_high",
    "drawdown_from_63d_high",
    "drawdown_from_126d_high",
    "rebound_from_20d_low",
    "rebound_from_63d_low",
    "base_range_20",
    "ma_20_over_ma_50",
    "ma_50_over_ma_200",
    "volatility_10",
    "volatility_20",
    "volatility_60",
    "volatility_ratio_10_60",
    "momentum_acceleration_20_63",
)
SCORE_TRANSFORMS = ("rank", "zscore")
PORTFOLIO_SIZES = (8, 10, 12)
UNIVERSE_ADV_THRESHOLDS = (50_000_000.0, 75_000_000.0, 100_000_000.0)
UNIVERSE_MCAP_THRESHOLDS = (10_000_000_000.0, 15_000_000_000.0, 20_000_000_000.0)
ADV_FEATURES = ("adv_20", "adv_63")
MAX_FILTERS = 6
MAX_SCORE_TERMS = 6


@dataclass(frozen=True, slots=True)
class FilterTemplate:
    feature: str
    operator: str
    values: tuple[float, ...]
    label: str


FILTER_LIBRARY: tuple[FilterTemplate, ...] = (
    FilterTemplate("price_vs_ma_20", ">", (0.0, 0.02, 0.05), "price above ma_20"),
    FilterTemplate("price_vs_ma_200", ">", (0.0, 0.02, 0.05), "price above ma_200"),
    FilterTemplate("price_vs_ma_50", ">", (0.0, 0.02, 0.05), "price above ma_50"),
    FilterTemplate("ma_20_over_ma_50", "<", (0.02, 0.04, 0.06, 0.10), "tight ma_20 over ma_50"),
    FilterTemplate("ma_50_over_ma_200", ">", (0.0, 0.02, 0.05), "ma_50 over ma_200"),
    FilterTemplate("momentum_5", ">", (0.0, 0.02, 0.04), "positive momentum_5"),
    FilterTemplate("momentum_20", ">", (0.0, 0.03, 0.05, 0.08), "positive momentum_20"),
    FilterTemplate("momentum_63", "<", (0.0, -0.05, -0.10, -0.15), "negative momentum_63"),
    FilterTemplate("momentum_63", ">", (0.0, 0.05, 0.10, 0.15), "positive momentum_63"),
    FilterTemplate("relative_volume_20", ">", (0.8, 0.9, 1.0, 1.1), "relative volume"),
    FilterTemplate("distance_to_63d_high", ">", (-0.10, -0.08, -0.05, -0.03), "near 63d high"),
    FilterTemplate("distance_to_126d_high", ">", (-0.10, -0.08, -0.05, -0.03), "near 126d high"),
    FilterTemplate("drawdown_from_63d_high", ">", (0.05, 0.10, 0.15, 0.20), "drawdown from 63d high"),
    FilterTemplate("drawdown_from_126d_high", ">", (0.08, 0.12, 0.18, 0.25), "drawdown from 126d high"),
    FilterTemplate("rebound_from_20d_low", ">", (0.03, 0.05, 0.08, 0.10), "rebound from 20d low"),
    FilterTemplate("rebound_from_63d_low", ">", (0.05, 0.08, 0.12, 0.18), "rebound from 63d low"),
    FilterTemplate("base_range_20", "<", (0.10, 0.15, 0.20, 0.25), "tight base range"),
    FilterTemplate("positive_day_ratio_20", ">", (0.50, 0.55, 0.60, 0.65), "positive-day ratio"),
    FilterTemplate("volatility_20", "<", (0.35, 0.45, 0.55, 0.65), "volatility cap"),
)


@dataclass(slots=True)
class AutoResearchConfig:
    strategy_path: Path
    results_path: Path
    research_log_path: Path
    output_dir: Path
    max_iterations: int | None = None
    pause_seconds: float = 0.0
    seed: int = 7
    log_baseline_if_missing: bool = True


@dataclass(slots=True)
class AutoResearchState:
    baseline_strategy: StrategySpec
    best_strategy: StrategySpec
    best_result: ShortTermBacktestResult
    iterations_completed: int
    improvements: int
    started_at_utc: str


def run_short_term_autoresearch(
    research_config: ResearchConfig,
    loop_config: AutoResearchConfig,
) -> AutoResearchState:
    rng = np.random.default_rng(loop_config.seed)
    started_at_utc = _started_at_utc()
    loop_config.output_dir.mkdir(parents=True, exist_ok=True)
    loop_config.results_path.parent.mkdir(parents=True, exist_ok=True)
    loop_config.research_log_path.parent.mkdir(parents=True, exist_ok=True)
    candidates_dir = loop_config.output_dir / "candidates"
    candidates_dir.mkdir(parents=True, exist_ok=True)

    baseline_strategy = load_strategy_spec(loop_config.strategy_path)
    feature_bundle = _load_feature_bundle(research_config, baseline_strategy.entry_frequency)
    best_result = _evaluate_strategy(feature_bundle, baseline_strategy, research_config)
    best_strategy = clone_strategy_spec(baseline_strategy)

    if loop_config.log_baseline_if_missing and _results_are_empty(loop_config.results_path):
        baseline_artifacts = ShortTermRunArtifacts(
            strategy=best_strategy,
            result=best_result,
            output_dir=loop_config.output_dir,
        )
        append_short_term_logs(
            artifacts=baseline_artifacts,
            results_path=loop_config.results_path,
            research_log_path=loop_config.research_log_path,
            description="autoresearch startup baseline",
        )

    export_short_term_outputs(best_result, loop_config.output_dir)
    write_strategy_spec(loop_config.strategy_path, best_strategy)
    write_strategy_spec(loop_config.output_dir / "best_strategy.md", best_strategy)
    _write_state(
        loop_config.output_dir / "autoresearch_state.json",
        best_strategy=best_strategy,
        best_result=best_result,
        iterations_completed=0,
        improvements=0,
    )

    iterations_completed = 0
    improvements = 0

    while loop_config.max_iterations is None or iterations_completed < loop_config.max_iterations:
        iterations_completed += 1
        candidate, description = _mutate_strategy(
            baseline_strategy=baseline_strategy,
            best_strategy=best_strategy,
            rng=rng,
            iteration=iterations_completed,
        )
        try:
            result = _evaluate_strategy(feature_bundle, candidate, research_config)
            artifacts = ShortTermRunArtifacts(
                strategy=candidate,
                result=result,
                output_dir=loop_config.output_dir,
            )
            log_entry = append_short_term_logs(
                artifacts=artifacts,
                results_path=loop_config.results_path,
                research_log_path=loop_config.research_log_path,
                description=description,
            )
            write_strategy_spec(candidates_dir / f"{log_entry.run_id}.md", candidate)
            if _is_better_strategy(candidate, result, best_strategy, best_result):
                best_strategy = clone_strategy_spec(candidate)
                best_result = result
                improvements += 1
                write_strategy_spec(loop_config.strategy_path, best_strategy)
                write_strategy_spec(loop_config.output_dir / "best_strategy.md", best_strategy)
                export_short_term_outputs(best_result, loop_config.output_dir)
                print(
                    f"[keep] iter={iterations_completed} metric={result.summary.metric:.6f} "
                    f"avg30={result.summary.average_total_return_30d:.2%} desc={description}"
                )
            else:
                print(
                    f"[discard] iter={iterations_completed} metric={result.summary.metric:.6f} "
                    f"avg30={result.summary.average_total_return_30d:.2%} desc={description}"
                )
        except Exception as exc:
            log_entry = append_short_term_failure_log(
                strategy_name=candidate.name,
                results_path=loop_config.results_path,
                research_log_path=loop_config.research_log_path,
                description=description,
                error_message=str(exc),
            )
            write_strategy_spec(candidates_dir / f"{log_entry.run_id}.md", candidate)
            print(f"[crash] iter={iterations_completed} desc={description} error={exc}")

        _write_state(
            loop_config.output_dir / "autoresearch_state.json",
            best_strategy=best_strategy,
            best_result=best_result,
            iterations_completed=iterations_completed,
            improvements=improvements,
        )
        if loop_config.pause_seconds > 0:
            time.sleep(loop_config.pause_seconds)

    return AutoResearchState(
        baseline_strategy=baseline_strategy,
        best_strategy=best_strategy,
        best_result=best_result,
        iterations_completed=iterations_completed,
        improvements=improvements,
        started_at_utc=started_at_utc,
    )


def _load_feature_bundle(
    research_config: ResearchConfig,
    entry_frequency: str,
) -> ShortTermFeatureBundle:
    data = load_daily_market_data(research_config)
    return build_short_term_feature_bundle(
        data=data,
        start_date=research_config.backtest.start_date,
        end_date=research_config.backtest.end_date,
        entry_frequency=entry_frequency,
    )


def _evaluate_strategy(
    feature_bundle: ShortTermFeatureBundle,
    strategy: StrategySpec,
    research_config: ResearchConfig,
) -> ShortTermBacktestResult:
    result = run_short_term_backtest(feature_bundle, strategy)
    min_vintages = max(strategy.min_vintages, research_config.backtest.min_forward_vintages)
    if result.summary.num_vintages < min_vintages:
        raise RuntimeError(
            "Short-term strategy did not produce enough historical instances. "
            f"Found {result.summary.num_vintages}, required at least {min_vintages}."
        )
    if result.latest_live_portfolio.empty:
        raise RuntimeError("Short-term strategy did not produce a live portfolio.")
    return result


def _mutate_strategy(
    baseline_strategy: StrategySpec,
    best_strategy: StrategySpec,
    rng: np.random.Generator,
    iteration: int,
) -> tuple[StrategySpec, str]:
    source = best_strategy if rng.random() < 0.8 else baseline_strategy
    candidate = clone_strategy_spec(source)
    mutations_applied: list[str] = []
    for _ in range(int(rng.integers(1, 4))):
        action = str(
            rng.choice(
                [
                    "tweak_weight",
                    "add_score_term",
                    "drop_score_term",
                    "replace_score_feature",
                    "switch_transform",
                    "tweak_filter",
                    "add_filter",
                    "remove_filter",
                    "adjust_portfolio",
                    "adjust_universe",
                ]
            )
        )
        description = _apply_mutation(candidate, action, rng)
        if description:
            mutations_applied.append(description)

    candidate.name = f"short_term_auto_{iteration:05d}"
    candidate.description = _summarize_strategy(candidate)
    if not mutations_applied:
        mutations_applied.append("no-op mutation fallback")
    return candidate, "; ".join(mutations_applied)


def _apply_mutation(
    strategy: StrategySpec,
    action: str,
    rng: np.random.Generator,
) -> str | None:
    if action == "tweak_weight":
        term = strategy.score_terms[int(rng.integers(0, len(strategy.score_terms)))]
        old_weight = term.weight
        term.weight = float(np.clip(term.weight + rng.choice([-0.15, -0.10, -0.05, 0.05, 0.10, 0.15]), -0.5, 0.6))
        if abs(term.weight) < 0.01:
            term.weight = 0.05 if old_weight >= 0 else -0.05
        return f"tweak weight {term.feature} {old_weight:.2f}->{term.weight:.2f}"

    if action == "add_score_term" and len(strategy.score_terms) < MAX_SCORE_TERMS:
        existing = {(item.feature, item.transform) for item in strategy.score_terms}
        options = [
            (feature, transform)
            for feature in SCORE_FEATURES
            for transform in SCORE_TRANSFORMS
            if (feature, transform) not in existing
        ]
        if not options:
            return None
        feature, transform = options[int(rng.integers(0, len(options)))]
        weight = float(rng.choice([0.05, 0.10, 0.15, 0.20]))
        if feature.startswith("volatility_"):
            weight *= -1.0
        strategy.score_terms.append(
            StrategyScoreTerm(feature=feature, transform=transform, weight=weight)
        )
        return f"add score term {feature} ({transform})"

    if action == "drop_score_term" and len(strategy.score_terms) > 3:
        idx = int(rng.integers(0, len(strategy.score_terms)))
        removed = strategy.score_terms.pop(idx)
        return f"drop score term {removed.feature} ({removed.transform})"

    if action == "replace_score_feature":
        idx = int(rng.integers(0, len(strategy.score_terms)))
        term = strategy.score_terms[idx]
        candidates = [feature for feature in SCORE_FEATURES if feature != term.feature]
        if not candidates:
            return None
        old_feature = term.feature
        term.feature = str(rng.choice(candidates))
        if term.feature.startswith("volatility_"):
            term.weight = -abs(term.weight)
        return f"replace score feature {old_feature}->{term.feature}"

    if action == "switch_transform":
        term = strategy.score_terms[int(rng.integers(0, len(strategy.score_terms)))]
        old_transform = term.transform
        choices = [item for item in SCORE_TRANSFORMS if item != term.transform]
        if not choices:
            return None
        term.transform = str(rng.choice(choices))
        return f"switch transform {term.feature} {old_transform}->{term.transform}"

    if action == "tweak_filter" and strategy.filters:
        idx = int(rng.integers(0, len(strategy.filters)))
        target = strategy.filters[idx]
        template = _find_filter_template(target)
        if template is None:
            return None
        old_value = target.value
        choices = [value for value in template.values if value != target.value]
        if not choices:
            return None
        target.value = float(rng.choice(choices))
        return f"tweak filter {target.feature} {old_value}->{target.value}"

    if action == "add_filter" and len(strategy.filters) < MAX_FILTERS:
        existing = {_filter_key(item) for item in strategy.filters}
        options = [
            StrategyFilter(feature=template.feature, operator=template.operator, value=value)
            for template in FILTER_LIBRARY
            for value in template.values
            if (template.feature, template.operator, float(value)) not in existing
        ]
        if not options:
            return None
        item = options[int(rng.integers(0, len(options)))]
        strategy.filters.append(item)
        return f"add filter {item.feature} {item.operator} {item.value}"

    if action == "remove_filter" and len(strategy.filters) > 3:
        idx = int(rng.integers(0, len(strategy.filters)))
        removed = strategy.filters.pop(idx)
        return f"remove filter {removed.feature}"

    if action == "adjust_portfolio":
        old_size = strategy.portfolio_size
        choices = [value for value in PORTFOLIO_SIZES if value != strategy.portfolio_size]
        strategy.portfolio_size = int(rng.choice(choices))
        return f"portfolio size {old_size}->{strategy.portfolio_size}"

    if action == "adjust_universe":
        choice = str(rng.choice(["adv_feature", "adv_threshold", "mcap_threshold"]))
        if choice == "adv_feature":
            old = strategy.adv_feature
            options = [value for value in ADV_FEATURES if value != strategy.adv_feature]
            strategy.adv_feature = str(rng.choice(options))
            return f"adv feature {old}->{strategy.adv_feature}"
        if choice == "adv_threshold":
            old = strategy.min_adv_inr
            options = [value for value in UNIVERSE_ADV_THRESHOLDS if value != strategy.min_adv_inr]
            strategy.min_adv_inr = float(rng.choice(options))
            return f"min adv {old:.0f}->{strategy.min_adv_inr:.0f}"
        old = strategy.min_market_cap_inr
        options = [value for value in UNIVERSE_MCAP_THRESHOLDS if value != strategy.min_market_cap_inr]
        strategy.min_market_cap_inr = float(rng.choice(options))
        return f"min mcap {old:.0f}->{strategy.min_market_cap_inr:.0f}"

    return None


def _is_better_strategy(
    candidate: StrategySpec,
    candidate_result: ShortTermBacktestResult,
    best_strategy: StrategySpec,
    best_result: ShortTermBacktestResult,
) -> bool:
    candidate_metric = candidate_result.summary.metric
    best_metric = best_result.summary.metric
    if candidate_metric > best_metric + 1e-9:
        return True
    candidate_complexity = strategy_complexity(candidate)
    best_complexity = strategy_complexity(best_strategy)
    if abs(candidate_metric - best_metric) <= 1e-4 and candidate_complexity < best_complexity:
        return True
    return False


def _filter_key(item: StrategyFilter) -> tuple[str, str, float]:
    return (item.feature, item.operator, float(item.value or 0.0))


def _find_filter_template(item: StrategyFilter) -> FilterTemplate | None:
    for template in FILTER_LIBRARY:
        if template.feature == item.feature and template.operator == item.operator:
            return template
    return None


def _results_are_empty(path: Path) -> bool:
    frame = load_results_history(path)
    return frame.empty


def _write_state(
    path: Path,
    best_strategy: StrategySpec,
    best_result: ShortTermBacktestResult,
    iterations_completed: int,
    improvements: int,
) -> None:
    payload = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "iterations_completed": iterations_completed,
        "improvements": improvements,
        "best_strategy": asdict(best_strategy),
        "best_summary": asdict(best_result.summary),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _started_at_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _summarize_strategy(strategy: StrategySpec) -> str:
    return (
        f"Autoresearch short-term strategy with {len(strategy.filters)} filters, "
        f"{len(strategy.score_terms)} score terms, portfolio size {strategy.portfolio_size}, "
        f"and {strategy.entry_frequency} entries."
    )
