from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from quantpilot.backtester import BacktestResult, BacktestStats


@dataclass(slots=True)
class RewardResult:
    reward: float
    raw_reward: float
    penalty: float
    consistency: float
    hit_rate: float
    num_vintages: int


def compute_reward(backtest: BacktestResult, complexity: int) -> RewardResult:
    if not backtest.vintage_results:
        penalty = 1.0 / (1.0 + max(complexity, 1))
        return RewardResult(0.0, 0.0, penalty, 0.0, 0.0, 0)

    vintage_rewards = np.array(
        [_reward_from_stats(vintage.stats) for vintage in backtest.vintage_results],
        dtype=float,
    )
    mean_reward = float(np.nanmean(vintage_rewards))
    median_reward = float(np.nanmedian(vintage_rewards))
    hit_rate = backtest.forward_summary.hit_rate
    dispersion = float(np.nanstd(vintage_rewards))
    consistency = max(0.1, hit_rate) / (1.0 + dispersion)
    raw_reward = 0.6 * mean_reward + 0.4 * median_reward
    penalty = 1.0 / (1.0 + max(complexity, 1))
    reward = raw_reward * consistency * penalty
    return RewardResult(
        reward=float(reward),
        raw_reward=float(raw_reward),
        penalty=float(penalty),
        consistency=float(consistency),
        hit_rate=float(hit_rate),
        num_vintages=len(backtest.vintage_results),
    )


def _reward_from_stats(stats: BacktestStats) -> float:
    cagr_component = np.sign(stats.cagr) * (abs(stats.cagr) ** 1.5)
    sharpe_component = stats.sharpe
    drawdown_component = max(0.0, 1.0 - stats.max_drawdown)
    alpha_component = 1.0 + stats.alpha
    return float(cagr_component * sharpe_component * drawdown_component * alpha_component)
