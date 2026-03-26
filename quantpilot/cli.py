from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from quantpilot.benchmark_correction_analysis import analyze_benchmark_corrections
from quantpilot.benchmark_drawdown_analysis import analyze_benchmark_drawdowns
from quantpilot.config import ResearchConfig
from quantpilot.dataset_updater import DatasetUpdateConfig, update_dataset
from quantpilot.public_fundamentals_builder import (
    PublicFundamentalsBuildConfig,
    build_public_fundamentals,
)
from quantpilot.search_agent import run_research
from quantpilot.short_term_agent_brief import AgentBriefConfig, build_agent_brief
from quantpilot.short_term_autoresearch import (
    AutoResearchConfig,
    run_short_term_autoresearch,
)
from quantpilot.short_term_layout import (
    DEFAULT_SHORT_TERM_RESEARCH_ROOT,
    SHORT_TERM_STRATEGY_FAMILIES,
    resolve_short_term_family_paths,
)
from quantpilot.short_term_research import (
    append_short_term_logs,
    migrate_results_to_json,
    run_short_term_research,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="QuantPilot autonomous research runner.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser(
        "build-dataset",
        help="Fetch NSE universe data plus Yahoo Finance prices and fundamentals.",
    )
    build_parser.add_argument("--output-dir", type=Path, default=Path("data"))
    build_parser.add_argument("--start-date", default="2012-01-01")
    build_parser.add_argument("--end-date", default=None)
    build_parser.add_argument("--benchmark-symbol", default="^NSEI")
    build_parser.add_argument(
        "--universe-source",
        default="indices",
        choices=["indices", "nse_equity_list"],
        help="Universe source: index constituents ('indices') or the full NSE equity list ('nse_equity_list').",
    )
    build_parser.add_argument(
        "--target-universe-size",
        type=int,
        default=None,
        help="When using nse_equity_list, prefilter by ADV+market cap and keep the top N symbols.",
    )
    build_parser.add_argument("--min-market-cap-inr", type=float, default=10_000_000_000.0)
    build_parser.add_argument("--min-adv-inr", type=float, default=50_000_000.0)
    build_parser.add_argument("--adv-lookback-days", type=int, default=63)
    build_parser.add_argument("--prefilter-lookback-days", type=int, default=120)
    build_parser.add_argument("--max-symbols", type=int, default=None)
    build_parser.add_argument("--price-batch-size", type=int, default=40)
    build_parser.add_argument("--max-workers", type=int, default=4)
    build_parser.add_argument("--pause-seconds", type=float, default=0.2)
    build_parser.add_argument("--fundamental-lag-days", type=int, default=45)

    update_parser = subparsers.add_parser(
        "update-dataset",
        help="Incrementally fetch missing daily benchmark and price rows into an existing dataset.",
    )
    update_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    update_parser.add_argument("--end-date", default=None)
    update_parser.add_argument("--benchmark-symbol", default="^NSEI")
    update_parser.add_argument("--price-batch-size", type=int, default=40)
    update_parser.add_argument("--pause-seconds", type=float, default=0.2)
    update_parser.add_argument("--lookback-buffer-days", type=int, default=7)

    public_fund_parser = subparsers.add_parser(
        "build-public-fundamentals",
        help="Backfill quarterly/annual fundamentals from NSE public filings (XBRL where available).",
    )
    public_fund_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    public_fund_parser.add_argument("--quarters", type=int, default=50)
    public_fund_parser.add_argument("--annual-years", type=int, default=15)
    public_fund_parser.add_argument("--max-symbols", type=int, default=None)
    public_fund_parser.add_argument("--max-workers", type=int, default=8)
    public_fund_parser.add_argument("--pause-seconds", type=float, default=0.05)

    combined_q_parser = subparsers.add_parser(
        "build-quarterly-results",
        help="Build a combined quarterly-results file (NSE backfill + Yahoo fundamentals) with a continuous quarter-end grid.",
    )
    combined_q_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    combined_q_parser.add_argument("--quarters", type=int, default=50)
    combined_q_parser.add_argument(
        "--output-filename",
        default="quarterly_results_combined.parquet",
        help="Output parquet filename inside --data-dir.",
    )

    run_parser = subparsers.add_parser("run", help="Run the factor search workflow.")
    run_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    run_parser.add_argument("--output-dir", type=Path, default=Path("output"))
    run_parser.add_argument("--start-date", default="2012-01-01")
    run_parser.add_argument("--end-date", default=None)
    run_parser.add_argument("--iterations", type=int, default=500)
    run_parser.add_argument("--top-n", type=int, default=10)
    run_parser.add_argument("--elite-size", type=int, default=40)
    run_parser.add_argument("--max-depth", type=int, default=3)
    run_parser.add_argument("--combine-top-k", type=int, default=5)
    run_parser.add_argument("--max-combination-terms", type=int, default=3)
    run_parser.add_argument("--forward-horizon-years", type=int, default=3)
    run_parser.add_argument("--min-forward-vintages", type=int, default=8)
    run_parser.add_argument("--seed", type=int, default=7)
    run_parser.add_argument("--synthetic", action="store_true")
    run_parser.add_argument("--synthetic-stocks", type=int, default=120)

    benchmark_drawdown_parser = subparsers.add_parser(
        "analyze-benchmark-drawdowns",
        help="Analyze long Nifty drawdown/recovery periods relative to prior all-time highs.",
    )
    benchmark_drawdown_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    benchmark_drawdown_parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output_benchmark_drawdowns"),
    )
    benchmark_drawdown_parser.add_argument("--threshold", type=float, default=0.05)
    benchmark_drawdown_parser.add_argument("--min-no-new-high-days", type=int, default=150)
    benchmark_drawdown_parser.add_argument("--top-n", type=int, default=10)

    benchmark_correction_parser = subparsers.add_parser(
        "analyze-benchmark-corrections",
        help="Analyze fast 10%+ Nifty corrections and forward returns from the correction trough.",
    )
    benchmark_correction_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    benchmark_correction_parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output_benchmark_corrections"),
    )
    benchmark_correction_parser.add_argument("--correction-threshold", type=float, default=0.10)
    benchmark_correction_parser.add_argument("--rebound-confirmation", type=float, default=0.05)
    benchmark_correction_parser.add_argument("--top-n", type=int, default=10)

    short_term_parser = subparsers.add_parser(
        "short-term-run",
        help="Run the 30-trading-day strategy evaluation workflow.",
    )
    short_term_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    short_term_parser.add_argument(
        "--strategy-family",
        choices=SHORT_TERM_STRATEGY_FAMILIES,
        default="breakout",
    )
    short_term_parser.add_argument(
        "--research-root",
        type=Path,
        default=DEFAULT_SHORT_TERM_RESEARCH_ROOT,
    )
    short_term_parser.add_argument(
        "--strategy-path",
        type=Path,
        default=None,
    )
    short_term_parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
    )
    short_term_parser.add_argument("--start-date", default="2012-01-01")
    short_term_parser.add_argument("--end-date", default=None)
    short_term_parser.add_argument(
        "--results-path",
        type=Path,
        default=None,
    )
    short_term_parser.add_argument(
        "--research-log-path",
        type=Path,
        default=None,
    )
    short_term_parser.add_argument(
        "--description",
        default="manual short-term strategy evaluation",
    )
    short_term_parser.add_argument("--synthetic", action="store_true")
    short_term_parser.add_argument("--synthetic-stocks", type=int, default=120)
    short_term_parser.add_argument("--log-run", action="store_true")

    autoresearch_parser = subparsers.add_parser(
        "short-term-autoresearch",
        help="Run the autonomous short-term strategy mutation loop.",
    )
    autoresearch_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    autoresearch_parser.add_argument(
        "--strategy-family",
        choices=SHORT_TERM_STRATEGY_FAMILIES,
        default="breakout",
    )
    autoresearch_parser.add_argument(
        "--research-root",
        type=Path,
        default=DEFAULT_SHORT_TERM_RESEARCH_ROOT,
    )
    autoresearch_parser.add_argument(
        "--strategy-path",
        type=Path,
        default=None,
    )
    autoresearch_parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
    )
    autoresearch_parser.add_argument("--start-date", default="2012-01-01")
    autoresearch_parser.add_argument("--end-date", default=None)
    autoresearch_parser.add_argument(
        "--results-path",
        type=Path,
        default=None,
    )
    autoresearch_parser.add_argument(
        "--research-log-path",
        type=Path,
        default=None,
    )
    autoresearch_parser.add_argument("--max-iterations", type=int, default=None)
    autoresearch_parser.add_argument("--pause-seconds", type=float, default=0.0)
    autoresearch_parser.add_argument("--seed", type=int, default=7)
    autoresearch_parser.add_argument("--synthetic", action="store_true")
    autoresearch_parser.add_argument("--synthetic-stocks", type=int, default=120)

    brief_parser = subparsers.add_parser(
        "short-term-agent-brief",
        help="Generate a handoff brief for the next LLM-driven strategy iteration.",
    )
    brief_parser.add_argument(
        "--strategy-family",
        choices=SHORT_TERM_STRATEGY_FAMILIES,
        default="breakout",
    )
    brief_parser.add_argument(
        "--research-root",
        type=Path,
        default=DEFAULT_SHORT_TERM_RESEARCH_ROOT,
    )
    brief_parser.add_argument(
        "--strategy-path",
        type=Path,
        default=None,
    )
    brief_parser.add_argument(
        "--results-path",
        type=Path,
        default=None,
    )
    brief_parser.add_argument(
        "--research-log-path",
        type=Path,
        default=None,
    )
    brief_parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
    )
    brief_parser.add_argument(
        "--brief-path",
        type=Path,
        default=None,
    )

    migrate_parser = subparsers.add_parser(
        "short-term-migrate-results",
        help="Convert legacy short-term results history into JSON format.",
    )
    migrate_parser.add_argument(
        "--source-path",
        type=Path,
        default=Path("results.tsv"),
    )
    migrate_parser.add_argument(
        "--target-path",
        type=Path,
        default=Path("results.json"),
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "build-dataset":
        from quantpilot.dataset_builder import DatasetBuildConfig, build_dataset

        config = DatasetBuildConfig(
            output_dir=args.output_dir,
            start_date=args.start_date,
            end_date=args.end_date,
            benchmark_symbol=args.benchmark_symbol,
            universe_source=args.universe_source,
            target_universe_size=args.target_universe_size,
            min_market_cap_inr=args.min_market_cap_inr,
            min_adv_inr=args.min_adv_inr,
            adv_lookback_days=args.adv_lookback_days,
            prefilter_lookback_days=args.prefilter_lookback_days,
            max_symbols=args.max_symbols,
            price_batch_size=args.price_batch_size,
            max_workers=args.max_workers,
            pause_seconds=args.pause_seconds,
            fundamental_lag_days=args.fundamental_lag_days,
        )
        summary = build_dataset(config)
        print(f"Universe size: {summary.universe_size}")
        print(f"Price rows: {summary.price_rows}")
        print(f"Fundamental rows: {summary.fundamental_rows}")
        print(f"Benchmark rows: {summary.benchmark_rows}")
        print(f"Failure rows: {summary.failure_rows}")
        print(f"Output dir: {summary.output_dir}")
        return

    if args.command == "update-dataset":
        summary = update_dataset(
            DatasetUpdateConfig(
                data_dir=args.data_dir,
                end_date=args.end_date,
                benchmark_symbol=args.benchmark_symbol,
                price_batch_size=args.price_batch_size,
                pause_seconds=args.pause_seconds,
                lookback_buffer_days=args.lookback_buffer_days,
            )
        )
        print(f"Data dir: {summary.data_dir}")
        print(f"Start date used: {summary.start_date_used}")
        print(f"End date used: {summary.end_date_used}")
        print(f"Previous price date: {summary.previous_price_date}")
        print(f"Updated price date: {summary.updated_price_date}")
        print(f"Previous benchmark date: {summary.previous_benchmark_date}")
        print(f"Updated benchmark date: {summary.updated_benchmark_date}")
        print(f"Price rows added: {summary.price_rows_added}")
        print(f"Benchmark rows added: {summary.benchmark_rows_added}")
        return

    if args.command == "build-public-fundamentals":
        report = build_public_fundamentals(
            PublicFundamentalsBuildConfig(
                data_dir=args.data_dir,
                quarters=args.quarters,
                annual_years=args.annual_years,
                max_symbols=args.max_symbols,
                max_workers=args.max_workers,
                pause_seconds=args.pause_seconds,
            )
        )
        print(f"Symbols: {report.symbols}")
        print(f"Quarterly rows: {report.quarterly_rows}")
        print(f"Annual rows: {report.annual_rows}")
        print(f"Fundamentals rows before: {report.fundamentals_rows_before}")
        print(f"Fundamentals rows after: {report.fundamentals_rows_after}")
        print(f"Output dir: {report.output_dir}")
        return

    if args.command == "build-quarterly-results":
        from quantpilot.quarterly_results_builder import (
            CombinedQuarterlyResultsConfig,
            build_combined_quarterly_results,
        )

        out_path = build_combined_quarterly_results(
            CombinedQuarterlyResultsConfig(
                data_dir=args.data_dir,
                quarters=args.quarters,
                output_filename=str(args.output_filename),
            )
        )
        print(f"Wrote: {out_path}")
        return

    if args.command == "run":
        config = ResearchConfig()
        config.data.data_dir = args.data_dir
        config.data.output_dir = args.output_dir
        config.data.use_synthetic_data = args.synthetic
        config.data.synthetic_stocks = args.synthetic_stocks
        config.backtest.start_date = args.start_date
        config.backtest.end_date = args.end_date
        config.backtest.top_n = args.top_n
        config.backtest.forward_horizon_years = args.forward_horizon_years
        config.backtest.min_forward_vintages = args.min_forward_vintages
        config.search.iterations = args.iterations
        config.search.elite_size = args.elite_size
        config.search.max_expression_depth = args.max_depth
        config.search.combine_top_k = args.combine_top_k
        config.search.max_combination_terms = args.max_combination_terms
        config.search.random_seed = args.seed
        results = run_research(config)
        best = results["best"]
        print(f"Best factor: {best.expression_text}")
        print(f"Reward: {best.reward:.6f}")
        print(
            f"Average {config.backtest.forward_horizon_years}-year CAGR: "
            f"{best.backtest.forward_summary.average_cagr:.2%}"
        )
        print(f"Average Sharpe: {best.backtest.forward_summary.average_sharpe:.2f}")
        print(
            "Average max drawdown: "
            f"{best.backtest.forward_summary.average_max_drawdown:.2%}"
        )
        print(
            "Average alpha vs benchmark: "
            f"{best.backtest.forward_summary.average_alpha:.2%}"
        )
        print(f"Hit rate: {best.backtest.forward_summary.hit_rate:.2%}")
        print(f"Vintages: {best.backtest.forward_summary.num_vintages}")
        return

    if args.command == "analyze-benchmark-drawdowns":
        analysis = analyze_benchmark_drawdowns(
            data_dir=args.data_dir,
            output_dir=args.output_dir,
            threshold=args.threshold,
            min_no_new_high_days=args.min_no_new_high_days,
            top_n=args.top_n,
        )
        top = analysis.drought_episodes.head(args.top_n)
        if top.empty:
            print("No qualifying drawdown episodes found.")
            return
        for row in top.itertuples(index=False):
            achieved = row.achieved_date.date() if pd.notna(row.achieved_date) else "ongoing"
            print(
                f"{row.peak_date.date()} -> {achieved} | "
                f"days_to_+{int(args.threshold * 100)}%={row.days_to_plus_threshold} | "
                f"days_to_next_ath={int(row.days_to_next_ath) if pd.notna(row.days_to_next_ath) else 'n/a'} | "
                f"max_drawdown={row.max_drawdown_pct:.2%}"
            )
        print(f"Output dir: {args.output_dir}")
        return

    if args.command == "analyze-benchmark-corrections":
        analysis = analyze_benchmark_corrections(
            data_dir=args.data_dir,
            output_dir=args.output_dir,
            correction_threshold=args.correction_threshold,
            rebound_confirmation=args.rebound_confirmation,
            top_n=args.top_n,
        )
        top = analysis.corrections.head(args.top_n)
        if top.empty:
            print("No qualifying correction episodes found.")
            return
        for row in top.itertuples(index=False):
            print(
                f"{row.peak_date.date()} -> {row.trough_date.date()} | "
                f"drop={row.drop_pct:.2%} | "
                f"trading_days={row.trading_days_peak_to_trough} | "
                f"next30={row.forward_30d_return:.2%} | "
                f"next60={row.forward_60d_return:.2%}"
            )
        print(f"Output dir: {args.output_dir}")
        return

    if args.command == "short-term-run":
        paths = resolve_short_term_family_paths(
            family=args.strategy_family,
            research_root=args.research_root,
            strategy_path=args.strategy_path,
            results_path=args.results_path,
            research_log_path=args.research_log_path,
            output_dir=args.output_dir,
        )
        config = ResearchConfig()
        config.data.data_dir = args.data_dir
        config.data.output_dir = paths.output_dir
        config.data.use_synthetic_data = args.synthetic
        config.data.synthetic_stocks = args.synthetic_stocks
        config.backtest.start_date = args.start_date
        config.backtest.end_date = args.end_date
        artifacts = run_short_term_research(
            config=config,
            strategy_path=paths.strategy_path,
            output_dir=paths.output_dir,
        )
        if args.log_run:
            append_short_term_logs(
                artifacts=artifacts,
                results_path=paths.results_path,
                research_log_path=paths.research_log_path,
                description=args.description,
            )
        summary = artifacts.result.summary
        print(f"Strategy: {artifacts.strategy.name}")
        print(f"Metric: {summary.metric:.6f}")
        print(f"Average 30d total return: {summary.average_total_return_30d:.2%}")
        print(f"Median 30d total return: {summary.median_total_return_30d:.2%}")
        print(f"Worst decile 30d return: {summary.worst_decile_return_30d:.2%}")
        print(f"Best rise 30d return: {summary.best_rise_return_30d:.2%}")
        print(f"Hit rate: {summary.hit_rate:.2%}")
        print(f"Average 30d alpha: {summary.average_alpha_30d:.2%}")
        print(f"Average Sharpe: {summary.average_sharpe:.2f}")
        print(f"Chained CAGR: {summary.chained_cagr:.2%}")
        print(f"Chained max drawdown: {summary.chained_max_drawdown:.2%}")
        print(f"Vintages: {summary.num_vintages}")
        return

    if args.command == "short-term-autoresearch":
        paths = resolve_short_term_family_paths(
            family=args.strategy_family,
            research_root=args.research_root,
            strategy_path=args.strategy_path,
            results_path=args.results_path,
            research_log_path=args.research_log_path,
            output_dir=args.output_dir,
        )
        config = ResearchConfig()
        config.data.data_dir = args.data_dir
        config.data.output_dir = paths.output_dir
        config.data.use_synthetic_data = args.synthetic
        config.data.synthetic_stocks = args.synthetic_stocks
        config.backtest.start_date = args.start_date
        config.backtest.end_date = args.end_date
        loop_config = AutoResearchConfig(
            strategy_path=paths.strategy_path,
            results_path=paths.results_path,
            research_log_path=paths.research_log_path,
            output_dir=paths.output_dir,
            max_iterations=args.max_iterations,
            pause_seconds=args.pause_seconds,
            seed=args.seed,
        )
        try:
            state = run_short_term_autoresearch(
                research_config=config,
                loop_config=loop_config,
            )
        except KeyboardInterrupt:
            print("Autoresearch interrupted by user.")
            return
        print(f"Iterations completed: {state.iterations_completed}")
        print(f"Improvements: {state.improvements}")
        print(f"Best strategy: {state.best_strategy.name}")
        print(f"Best metric: {state.best_result.summary.metric:.6f}")
        print(
            f"Best average 30d total return: "
            f"{state.best_result.summary.average_total_return_30d:.2%}"
        )
        return

    if args.command == "short-term-agent-brief":
        paths = resolve_short_term_family_paths(
            family=args.strategy_family,
            research_root=args.research_root,
            strategy_path=args.strategy_path,
            results_path=args.results_path,
            research_log_path=args.research_log_path,
            brief_path=args.brief_path,
            output_dir=args.output_dir,
        )
        path = build_agent_brief(
            AgentBriefConfig(
                strategy_path=paths.strategy_path,
                results_path=paths.results_path,
                research_log_path=paths.research_log_path,
                output_dir=paths.output_dir,
                brief_path=paths.brief_path,
            )
        )
        print(f"Agent brief written to: {path}")
        return

    if args.command == "short-term-migrate-results":
        path = migrate_results_to_json(args.source_path, args.target_path)
        print(f"Results JSON written to: {path}")


if __name__ == "__main__":
    main()
