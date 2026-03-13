from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

import pandas as pd

from quantpilot.backtester import BacktestResult, run_backtest
from quantpilot.config import ResearchConfig
from quantpilot.data_loader import MarketDataBundle, load_market_data
from quantpilot.factor_engine import Expression
from quantpilot.factor_generator import FactorGenerator
from quantpilot.portfolio_builder import build_equal_weight_portfolio
from quantpilot.reward_function import compute_reward


@dataclass(slots=True)
class SearchEntry:
    expression: Expression
    expression_text: str
    reward: float
    raw_reward: float
    penalty: float
    consistency: float
    complexity: int
    hit_rate: float
    num_vintages: int
    backtest: BacktestResult


def run_research(config: ResearchConfig) -> dict[str, object]:
    data = load_market_data(config)
    search_agent = AutonomousResearchAgent(config, data)
    results = search_agent.run()
    _export_outputs(config, results)
    return results


class AutonomousResearchAgent:
    def __init__(self, config: ResearchConfig, data: MarketDataBundle) -> None:
        self.config = config
        self.data = data
        variables = self._discover_variables(data.feature_panel)
        if not variables:
            raise ValueError("No numeric research variables were available in the feature panel.")
        self.generator = FactorGenerator(
            variables=variables,
            max_depth=config.search.max_expression_depth,
            seed=config.search.random_seed,
        )

    def run(self) -> dict[str, object]:
        leaderboard: list[SearchEntry] = []
        seen: set[str] = set()

        for _ in range(self.config.search.iterations):
            expression = self._propose_expression(leaderboard)
            expression_text = expression.to_string()
            if expression_text in seen:
                continue
            seen.add(expression_text)

            entry = self._evaluate_expression(expression)
            if entry is None:
                continue
            leaderboard.append(entry)
            leaderboard.sort(key=lambda item: item.reward, reverse=True)
            leaderboard = leaderboard[: max(self.config.search.elite_size * 3, 50)]

        leaderboard = self._evaluate_combinations(leaderboard, seen)
        leaderboard.sort(key=lambda item: item.reward, reverse=True)
        leaderboard = leaderboard[: self.config.search.elite_size]
        if not leaderboard:
            raise RuntimeError(
                "The search loop did not produce any valid factor. "
                "Check data coverage, liquidity filters, and input schema."
            )

        best = leaderboard[0]
        final_portfolio = _latest_portfolio_slice(best.backtest.portfolio)
        return {
            "leaderboard": leaderboard,
            "best": best,
            "final_portfolio": final_portfolio,
            "data": self.data,
        }

    def _propose_expression(self, leaderboard: list[SearchEntry]) -> Expression:
        if not leaderboard:
            return self.generator.generate()

        draw = self.generator.rng.random()
        elite = leaderboard[: self.config.search.elite_size]
        if draw < self.config.search.mutation_probability:
            parent = elite[int(self.generator.rng.integers(0, len(elite)))].expression
            return self.generator.mutate(parent)
        if (
            draw
            < self.config.search.mutation_probability
            + self.config.search.combination_probability
            and len(elite) >= 2
        ):
            left = elite[int(self.generator.rng.integers(0, len(elite)))].expression
            right = elite[int(self.generator.rng.integers(0, len(elite)))].expression
            return self.generator.combine(left, right)
        return self.generator.generate()

    def _evaluate_expression(self, expression: Expression) -> SearchEntry | None:
        try:
            factor_scores = expression.evaluate(self.data.feature_panel)
        except Exception:
            return None

        if factor_scores.dropna().empty:
            return None

        portfolio = build_equal_weight_portfolio(
            factor_scores=factor_scores,
            eligibility_mask=self.data.feature_panel["is_eligible"],
            top_n=self.config.backtest.top_n,
        )
        if portfolio.empty:
            return None

        backtest = run_backtest(
            prices=self.data.prices,
            benchmark=self.data.benchmark,
            portfolio=portfolio,
            rebalance_dates=self.data.rebalance_dates,
            risk_free_rate=self.config.backtest.risk_free_rate,
            forward_horizon_years=self.config.backtest.forward_horizon_years,
        )
        if backtest.forward_summary.num_vintages < self.config.backtest.min_forward_vintages:
            return None

        complexity = expression.complexity()
        reward = compute_reward(backtest, complexity)
        return SearchEntry(
            expression=expression,
            expression_text=expression.to_string(),
            reward=reward.reward,
            raw_reward=reward.raw_reward,
            penalty=reward.penalty,
            consistency=reward.consistency,
            complexity=complexity,
            hit_rate=reward.hit_rate,
            num_vintages=reward.num_vintages,
            backtest=backtest,
        )

    def _evaluate_combinations(
        self,
        leaderboard: list[SearchEntry],
        seen: set[str],
    ) -> list[SearchEntry]:
        top_expressions = [
            entry.expression for entry in leaderboard[: self.config.search.combine_top_k]
        ]
        candidates = self.generator.generate_combinations(
            expressions=top_expressions,
            max_terms=self.config.search.max_combination_terms,
        )
        for expression in candidates:
            text = expression.to_string()
            if text in seen:
                continue
            seen.add(text)
            entry = self._evaluate_expression(expression)
            if entry is not None:
                leaderboard.append(entry)
        return leaderboard

    @staticmethod
    def _discover_variables(panel: pd.DataFrame) -> list[str]:
        excluded = {
            "is_eligible",
            "fund_report_date",
            "fund_available_date",
            "report_date",
            "returns",
            "close",
            "volume",
        }
        candidates = []
        for column in panel.columns:
            if column in excluded:
                continue
            if not pd.api.types.is_numeric_dtype(panel[column]):
                continue
            candidates.append(column)
        return sorted(set(candidates))


def _latest_portfolio_slice(portfolio: pd.DataFrame) -> pd.DataFrame:
    if portfolio.empty:
        return portfolio
    latest_date = portfolio.index.get_level_values("date").max()
    latest = portfolio.xs(latest_date, level="date").reset_index()
    latest.insert(0, "date", latest_date)
    return latest.sort_values("weight", ascending=False)


def _leaderboard_frame(entries: list[SearchEntry]) -> pd.DataFrame:
    rows = []
    for rank, entry in enumerate(entries, start=1):
        rows.append(
            {
                "rank": rank,
                "expression": entry.expression_text,
                "reward": entry.reward,
                "raw_reward": entry.raw_reward,
                "consistency": entry.consistency,
                "penalty": entry.penalty,
                "complexity": entry.complexity,
                "hit_rate": entry.hit_rate,
                "num_vintages": entry.num_vintages,
                "forward_cagr": entry.backtest.forward_summary.average_cagr,
                "forward_sharpe": entry.backtest.forward_summary.average_sharpe,
                "forward_max_drawdown": entry.backtest.forward_summary.average_max_drawdown,
                "forward_alpha": entry.backtest.forward_summary.average_alpha,
                "full_sample_cagr": entry.backtest.stats.cagr,
                "full_sample_sharpe": entry.backtest.stats.sharpe,
                "full_sample_max_drawdown": entry.backtest.stats.max_drawdown,
                "full_sample_alpha": entry.backtest.stats.alpha,
            }
        )
    return pd.DataFrame(rows)


def _vintage_frame(backtest: BacktestResult) -> pd.DataFrame:
    rows = []
    for vintage in backtest.vintage_results:
        rows.append(
            {
                "start_date": vintage.start_date,
                "end_date": vintage.end_date,
                "total_return": vintage.stats.total_return,
                "cagr": vintage.stats.cagr,
                "volatility": vintage.stats.volatility,
                "sharpe": vintage.stats.sharpe,
                "max_drawdown": vintage.stats.max_drawdown,
                "benchmark_cagr": vintage.stats.benchmark_cagr,
                "alpha": vintage.stats.alpha,
            }
        )
    return pd.DataFrame(rows)


def _export_outputs(config: ResearchConfig, results: dict[str, object]) -> None:
    output_dir = config.data.output_dir
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    leaderboard = results["leaderboard"]
    best: SearchEntry = results["best"]
    final_portfolio: pd.DataFrame = results["final_portfolio"]

    leaderboard_frame = _leaderboard_frame(leaderboard)
    leaderboard_frame.to_csv(output_dir / "leaderboard.csv", index=False)
    best.backtest.equity_curve.rename("equity_curve").to_csv(
        output_dir / "top_factor_equity_curve.csv",
        header=True,
    )
    best.backtest.benchmark_equity_curve.rename("benchmark_equity_curve").to_csv(
        output_dir / "benchmark_equity_curve.csv",
        header=True,
    )
    _vintage_frame(best.backtest).to_csv(output_dir / "forward_vintages.csv", index=False)
    final_portfolio.to_csv(output_dir / "final_portfolio.csv", index=False)

    summary = {
        "best_expression": best.expression_text,
        "reward": best.reward,
        "raw_reward": best.raw_reward,
        "consistency": best.consistency,
        "penalty": best.penalty,
        "hit_rate": best.hit_rate,
        "num_vintages": best.num_vintages,
        "full_sample_stats": asdict(best.backtest.stats),
        "forward_summary": asdict(best.backtest.forward_summary),
        "vintages": [
            {
                "start_date": str(vintage.start_date.date()),
                "end_date": str(vintage.end_date.date()),
                "stats": asdict(vintage.stats),
            }
            for vintage in best.backtest.vintage_results
        ],
        "output_dir": str(output_dir),
    }
    with (output_dir / "search_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    try:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(10, 5))
        best.backtest.equity_curve.plot(ax=ax, label="Full Sample Strategy")
        best.backtest.benchmark_equity_curve.plot(ax=ax, label="Benchmark")
        ax.set_title("Full Sample Equity Curve")
        ax.set_ylabel("Growth of 1.0")
        ax.legend()
        fig.tight_layout()
        fig.savefig(output_dir / "equity_curve.png", dpi=150)
        plt.close(fig)
    except Exception:
        pass
