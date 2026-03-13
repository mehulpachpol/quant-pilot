from __future__ import annotations

import argparse
from pathlib import Path

from quantpilot.config import ResearchConfig
from quantpilot.search_agent import run_research
from quantpilot.short_term_agent_brief import AgentBriefConfig, build_agent_brief
from quantpilot.short_term_autoresearch import (
    AutoResearchConfig,
    run_short_term_autoresearch,
)
from quantpilot.short_term_research import (
    append_short_term_logs,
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
    build_parser.add_argument("--max-symbols", type=int, default=None)
    build_parser.add_argument("--price-batch-size", type=int, default=40)
    build_parser.add_argument("--max-workers", type=int, default=4)
    build_parser.add_argument("--pause-seconds", type=float, default=0.2)
    build_parser.add_argument("--fundamental-lag-days", type=int, default=45)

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

    short_term_parser = subparsers.add_parser(
        "short-term-run",
        help="Run the 30-trading-day strategy evaluation workflow.",
    )
    short_term_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    short_term_parser.add_argument(
        "--strategy-path",
        type=Path,
        default=Path("strategy.md"),
    )
    short_term_parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output_short_term"),
    )
    short_term_parser.add_argument("--start-date", default="2012-01-01")
    short_term_parser.add_argument("--end-date", default=None)
    short_term_parser.add_argument(
        "--results-path",
        type=Path,
        default=Path("results.tsv"),
    )
    short_term_parser.add_argument(
        "--research-log-path",
        type=Path,
        default=Path("research_log.md"),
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
        "--strategy-path",
        type=Path,
        default=Path("strategy.md"),
    )
    autoresearch_parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output_short_term_autoresearch"),
    )
    autoresearch_parser.add_argument("--start-date", default="2012-01-01")
    autoresearch_parser.add_argument("--end-date", default=None)
    autoresearch_parser.add_argument(
        "--results-path",
        type=Path,
        default=Path("results.tsv"),
    )
    autoresearch_parser.add_argument(
        "--research-log-path",
        type=Path,
        default=Path("research_log.md"),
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
        "--strategy-path",
        type=Path,
        default=Path("strategy.md"),
    )
    brief_parser.add_argument(
        "--results-path",
        type=Path,
        default=Path("results.tsv"),
    )
    brief_parser.add_argument(
        "--research-log-path",
        type=Path,
        default=Path("research_log.md"),
    )
    brief_parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output_short_term_autoresearch"),
    )
    brief_parser.add_argument(
        "--brief-path",
        type=Path,
        default=Path("agent_brief.md"),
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

    if args.command == "short-term-run":
        config = ResearchConfig()
        config.data.data_dir = args.data_dir
        config.data.output_dir = args.output_dir
        config.data.use_synthetic_data = args.synthetic
        config.data.synthetic_stocks = args.synthetic_stocks
        config.backtest.start_date = args.start_date
        config.backtest.end_date = args.end_date
        artifacts = run_short_term_research(
            config=config,
            strategy_path=args.strategy_path,
            output_dir=args.output_dir,
        )
        if args.log_run:
            append_short_term_logs(
                artifacts=artifacts,
                results_path=args.results_path,
                research_log_path=args.research_log_path,
                description=args.description,
            )
        summary = artifacts.result.summary
        print(f"Strategy: {artifacts.strategy.name}")
        print(f"Metric: {summary.metric:.6f}")
        print(f"Average 30d total return: {summary.average_total_return_30d:.2%}")
        print(f"Median 30d total return: {summary.median_total_return_30d:.2%}")
        print(f"Worst decile 30d return: {summary.worst_decile_return_30d:.2%}")
        print(f"Hit rate: {summary.hit_rate:.2%}")
        print(f"Average 30d alpha: {summary.average_alpha_30d:.2%}")
        print(f"Average Sharpe: {summary.average_sharpe:.2f}")
        print(f"Chained CAGR: {summary.chained_cagr:.2%}")
        print(f"Chained max drawdown: {summary.chained_max_drawdown:.2%}")
        print(f"Vintages: {summary.num_vintages}")
        return

    if args.command == "short-term-autoresearch":
        config = ResearchConfig()
        config.data.data_dir = args.data_dir
        config.data.output_dir = args.output_dir
        config.data.use_synthetic_data = args.synthetic
        config.data.synthetic_stocks = args.synthetic_stocks
        config.backtest.start_date = args.start_date
        config.backtest.end_date = args.end_date
        loop_config = AutoResearchConfig(
            strategy_path=args.strategy_path,
            results_path=args.results_path,
            research_log_path=args.research_log_path,
            output_dir=args.output_dir,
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
        path = build_agent_brief(
            AgentBriefConfig(
                strategy_path=args.strategy_path,
                results_path=args.results_path,
                research_log_path=args.research_log_path,
                output_dir=args.output_dir,
                brief_path=args.brief_path,
            )
        )
        print(f"Agent brief written to: {path}")


if __name__ == "__main__":
    main()
