from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd

from quantpilot.config import ResearchConfig
from quantpilot.data_loader import load_daily_market_data
from quantpilot.short_term_backtester import ShortTermBacktestResult, run_short_term_backtest
from quantpilot.short_term_features import build_short_term_feature_bundle
from quantpilot.short_term_strategy import StrategySpec, load_strategy_spec

RESULTS_HEADER = (
    "run_id\ttimestamp_utc\tstrategy_name\tmetric\tavg_total_return_30d\t"
    "hit_rate\tmedian_total_return_30d\tworst_decile_return_30d\t"
    "avg_alpha_30d\tnum_vintages\tstatus\tdescription\n"
)


@dataclass(slots=True)
class ShortTermRunArtifacts:
    strategy: StrategySpec
    result: ShortTermBacktestResult
    output_dir: Path


@dataclass(slots=True)
class ShortTermLogEntry:
    run_id: str
    status: str


def run_short_term_research(
    config: ResearchConfig,
    strategy_path: Path,
    output_dir: Path,
) -> ShortTermRunArtifacts:
    strategy = load_strategy_spec(strategy_path)
    data = load_daily_market_data(config)
    features = build_short_term_feature_bundle(
        data=data,
        start_date=config.backtest.start_date,
        end_date=config.backtest.end_date,
        entry_frequency=strategy.entry_frequency,
    )
    result = run_short_term_backtest(features, strategy)
    if result.summary.num_vintages < max(strategy.min_vintages, config.backtest.min_forward_vintages):
        raise RuntimeError(
            "Short-term strategy did not produce enough historical instances. "
            f"Found {result.summary.num_vintages}, required at least "
            f"{max(strategy.min_vintages, config.backtest.min_forward_vintages)}."
        )
    output_dir.mkdir(parents=True, exist_ok=True)
    export_short_term_outputs(result, output_dir)
    return ShortTermRunArtifacts(strategy=strategy, result=result, output_dir=output_dir)


def append_short_term_logs(
    artifacts: ShortTermRunArtifacts,
    results_path: Path,
    research_log_path: Path,
    description: str,
) -> ShortTermLogEntry:
    summary = artifacts.result.summary
    run_id = datetime.now(timezone.utc).strftime("st30-%Y%m%d-%H%M%S")
    status = _derive_status(results_path, summary.metric)
    _append_results_row(
        results_path,
        [
            run_id,
            datetime.now(timezone.utc).isoformat(),
            artifacts.strategy.name,
            f"{summary.metric:.6f}",
            f"{summary.average_total_return_30d:.6f}",
            f"{summary.hit_rate:.6f}",
            f"{summary.median_total_return_30d:.6f}",
            f"{summary.worst_decile_return_30d:.6f}",
            f"{summary.average_alpha_30d:.6f}",
            str(summary.num_vintages),
            status,
            description.replace("\t", " ").strip(),
        ],
    )

    log_lines = [
        "",
        f"## {run_id}",
        "",
        f"- Strategy: `{artifacts.strategy.name}`",
        f"- Description: {description}",
        f"- Metric: `{summary.metric:.6f}`",
        f"- Avg 30d return: `{summary.average_total_return_30d:.2%}`",
        f"- Hit rate: `{summary.hit_rate:.2%}`",
        f"- Median 30d return: `{summary.median_total_return_30d:.2%}`",
        f"- Worst decile 30d return: `{summary.worst_decile_return_30d:.2%}`",
        f"- Avg alpha 30d: `{summary.average_alpha_30d:.2%}`",
        f"- Num vintages: `{summary.num_vintages}`",
        f"- Status: `{status}`",
    ]
    with research_log_path.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(log_lines))
    return ShortTermLogEntry(run_id=run_id, status=status)


def append_short_term_failure_log(
    strategy_name: str,
    results_path: Path,
    research_log_path: Path,
    description: str,
    error_message: str,
) -> ShortTermLogEntry:
    run_id = datetime.now(timezone.utc).strftime("st30-%Y%m%d-%H%M%S")
    status = "crash"
    _append_results_row(
        results_path,
        [
            run_id,
            datetime.now(timezone.utc).isoformat(),
            strategy_name,
            "0.000000",
            "0.000000",
            "0.000000",
            "0.000000",
            "0.000000",
            "0.000000",
            "0",
            status,
            f"{description.replace('\t', ' ').strip()} | error: {error_message.replace(chr(9), ' ')}",
        ],
    )
    log_lines = [
        "",
        f"## {run_id}",
        "",
        f"- Strategy: `{strategy_name}`",
        f"- Description: {description}",
        f"- Error: `{error_message}`",
        f"- Status: `{status}`",
    ]
    with research_log_path.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(log_lines))
    return ShortTermLogEntry(run_id=run_id, status=status)


def _derive_status(results_path: Path, metric: float) -> str:
    if not results_path.exists():
        return "keep"
    try:
        frame = pd.read_csv(results_path, sep="\t")
    except Exception:
        return "keep"
    if frame.empty or "metric" not in frame.columns:
        return "keep"
    best_metric = pd.to_numeric(frame["metric"], errors="coerce").max()
    if pd.isna(best_metric) or metric > float(best_metric):
        return "keep"
    return "discard"


def export_short_term_outputs(
    result: ShortTermBacktestResult,
    output_dir: Path,
) -> None:
    _vintage_frame(result).to_csv(output_dir / "short_term_vintages.csv", index=False)
    result.latest_live_portfolio.to_csv(output_dir / "short_term_live_portfolio.csv", index=False)
    result.chained_equity_curve.rename("equity_curve").to_csv(
        output_dir / "short_term_chained_equity_curve.csv",
        header=True,
    )
    result.benchmark_equity_curve.rename("benchmark_equity_curve").to_csv(
        output_dir / "short_term_benchmark_equity_curve.csv",
        header=True,
    )
    summary = {
        "strategy": asdict(result.strategy),
        "summary": asdict(result.summary),
        "latest_live_portfolio_date": (
            str(result.latest_live_portfolio.iloc[0]["date"].date())
            if not result.latest_live_portfolio.empty
            else None
        ),
    }
    with (output_dir / "short_term_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)


def _append_results_row(results_path: Path, values: list[str]) -> None:
    if not results_path.exists():
        results_path.write_text(RESULTS_HEADER, encoding="utf-8")
    line = "\t".join(values)
    with results_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{line}\n")


def _vintage_frame(result: ShortTermBacktestResult) -> pd.DataFrame:
    rows = []
    for vintage in result.vintages:
        rows.append(
            {
                "entry_date": vintage.entry_date,
                "exit_date": vintage.exit_date,
                "total_return": vintage.stats.total_return,
                "benchmark_return": vintage.stats.benchmark_return,
                "alpha_return": vintage.stats.alpha_return,
                "cagr": vintage.stats.cagr,
                "benchmark_cagr": vintage.stats.benchmark_cagr,
                "alpha_cagr": vintage.stats.alpha_cagr,
                "volatility": vintage.stats.volatility,
                "sharpe": vintage.stats.sharpe,
                "max_drawdown": vintage.stats.max_drawdown,
                "holdings": ",".join(vintage.holdings.index.astype(str).tolist()),
            }
        )
    return pd.DataFrame(rows)
