from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(slots=True)
class BacktestStats:
    total_return: float
    cagr: float
    volatility: float
    sharpe: float
    max_drawdown: float
    benchmark_cagr: float
    alpha: float


@dataclass(slots=True)
class ForwardSummary:
    average_total_return: float
    average_cagr: float
    average_volatility: float
    average_sharpe: float
    average_max_drawdown: float
    average_benchmark_cagr: float
    average_alpha: float
    hit_rate: float
    num_vintages: int


@dataclass(slots=True)
class VintageResult:
    start_date: pd.Timestamp
    end_date: pd.Timestamp
    daily_returns: pd.Series
    equity_curve: pd.Series
    benchmark_equity_curve: pd.Series
    stats: BacktestStats


@dataclass(slots=True)
class BacktestResult:
    portfolio: pd.DataFrame
    daily_returns: pd.Series
    equity_curve: pd.Series
    benchmark_equity_curve: pd.Series
    stats: BacktestStats
    vintage_results: list[VintageResult]
    forward_summary: ForwardSummary


def run_backtest(
    prices: pd.DataFrame,
    benchmark: pd.DataFrame,
    portfolio: pd.DataFrame,
    rebalance_dates: pd.DatetimeIndex,
    risk_free_rate: float = 0.0,
    forward_horizon_years: int = 3,
) -> BacktestResult:
    daily_returns = _build_portfolio_returns(prices, portfolio, rebalance_dates)
    equity_curve = _equity_from_returns(daily_returns)
    aligned_benchmark_returns = benchmark["returns"].reindex(daily_returns.index).fillna(0.0)
    benchmark_equity_curve = _equity_from_returns(aligned_benchmark_returns)
    stats = _compute_stats(daily_returns, aligned_benchmark_returns, risk_free_rate)
    vintage_results = _build_forward_vintages(
        portfolio_returns=daily_returns,
        benchmark_returns=aligned_benchmark_returns,
        rebalance_dates=rebalance_dates,
        risk_free_rate=risk_free_rate,
        horizon_years=forward_horizon_years,
    )
    forward_summary = _summarize_vintages(vintage_results)
    return BacktestResult(
        portfolio=portfolio,
        daily_returns=daily_returns,
        equity_curve=equity_curve,
        benchmark_equity_curve=benchmark_equity_curve,
        stats=stats,
        vintage_results=vintage_results,
        forward_summary=forward_summary,
    )


def _build_portfolio_returns(
    prices: pd.DataFrame,
    portfolio: pd.DataFrame,
    rebalance_dates: pd.DatetimeIndex,
) -> pd.Series:
    all_dates = prices.index.get_level_values("date").unique().sort_values()
    returns = prices["returns"].unstack("symbol").sort_index()
    slices: list[pd.Series] = []

    portfolio_dates = set(portfolio.index.get_level_values("date"))
    for idx, rebalance_date in enumerate(rebalance_dates):
        if rebalance_date not in portfolio_dates:
            continue
        holdings = portfolio.xs(rebalance_date, level="date")
        if holdings.empty:
            continue
        start_pos = all_dates.searchsorted(rebalance_date, side="right")
        if start_pos >= len(all_dates):
            continue
        start_date = all_dates[start_pos]
        if idx + 1 < len(rebalance_dates):
            next_rebalance = rebalance_dates[idx + 1]
            interval_dates = all_dates[(all_dates >= start_date) & (all_dates <= next_rebalance)]
        else:
            interval_dates = all_dates[all_dates >= start_date]
        symbols = holdings.index.tolist()
        interval = returns.reindex(interval_dates)[symbols]
        slices.append(interval.mean(axis=1, skipna=True).fillna(0.0))

    if not slices:
        return pd.Series(dtype=float)
    daily_portfolio_returns = pd.concat(slices)
    daily_portfolio_returns = daily_portfolio_returns[
        ~daily_portfolio_returns.index.duplicated(keep="first")
    ]
    return daily_portfolio_returns.sort_index()


def _build_forward_vintages(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
    rebalance_dates: pd.DatetimeIndex,
    risk_free_rate: float,
    horizon_years: int,
) -> list[VintageResult]:
    if portfolio_returns.empty:
        return []

    max_available_date = portfolio_returns.index.max()
    results: list[VintageResult] = []
    for start_date in rebalance_dates:
        horizon_target = start_date + pd.DateOffset(years=horizon_years)
        if horizon_target > max_available_date:
            continue
        window_returns = portfolio_returns[
            (portfolio_returns.index > start_date) & (portfolio_returns.index <= horizon_target)
        ]
        if window_returns.empty:
            continue
        window_benchmark = benchmark_returns.reindex(window_returns.index).fillna(0.0)
        window_end = window_returns.index.max()
        results.append(
            VintageResult(
                start_date=start_date,
                end_date=window_end,
                daily_returns=window_returns,
                equity_curve=_equity_from_returns(window_returns),
                benchmark_equity_curve=_equity_from_returns(window_benchmark),
                stats=_compute_stats(window_returns, window_benchmark, risk_free_rate),
            )
        )
    return results


def _summarize_vintages(vintage_results: list[VintageResult]) -> ForwardSummary:
    if not vintage_results:
        return ForwardSummary(0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0)

    stats = [vintage.stats for vintage in vintage_results]
    hit_rate = float(np.mean([item.alpha > 0.0 for item in stats]))
    return ForwardSummary(
        average_total_return=float(np.mean([item.total_return for item in stats])),
        average_cagr=float(np.mean([item.cagr for item in stats])),
        average_volatility=float(np.mean([item.volatility for item in stats])),
        average_sharpe=float(np.mean([item.sharpe for item in stats])),
        average_max_drawdown=float(np.mean([item.max_drawdown for item in stats])),
        average_benchmark_cagr=float(np.mean([item.benchmark_cagr for item in stats])),
        average_alpha=float(np.mean([item.alpha for item in stats])),
        hit_rate=hit_rate,
        num_vintages=len(vintage_results),
    )


def _equity_from_returns(returns: pd.Series) -> pd.Series:
    if returns.empty:
        return pd.Series(dtype=float)
    return (1.0 + returns.fillna(0.0)).cumprod()


def _compute_stats(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
    risk_free_rate: float,
) -> BacktestStats:
    if portfolio_returns.empty:
        return BacktestStats(0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0)

    equity = _equity_from_returns(portfolio_returns)
    benchmark_equity = _equity_from_returns(benchmark_returns)
    total_return = equity.iloc[-1] - 1.0
    cagr = _annualized_growth(equity)
    benchmark_cagr = _annualized_growth(benchmark_equity)
    volatility = portfolio_returns.std(ddof=0) * np.sqrt(252)
    excess_daily = portfolio_returns - (risk_free_rate / 252.0)
    sharpe = 0.0
    if excess_daily.std(ddof=0) > 0:
        sharpe = excess_daily.mean() / excess_daily.std(ddof=0) * np.sqrt(252)
    drawdown = equity / equity.cummax() - 1.0
    max_drawdown = abs(drawdown.min())
    alpha = cagr - benchmark_cagr
    return BacktestStats(
        total_return=float(total_return),
        cagr=float(cagr),
        volatility=float(volatility),
        sharpe=float(sharpe),
        max_drawdown=float(max_drawdown),
        benchmark_cagr=float(benchmark_cagr),
        alpha=float(alpha),
    )


def _annualized_growth(equity_curve: pd.Series) -> float:
    if equity_curve.empty or len(equity_curve) < 2:
        return 0.0
    days = (equity_curve.index[-1] - equity_curve.index[0]).days
    if days <= 0:
        return 0.0
    return equity_curve.iloc[-1] ** (365.25 / days) - 1.0
