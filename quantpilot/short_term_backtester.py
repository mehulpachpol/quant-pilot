from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from quantpilot.short_term_features import ShortTermFeatureBundle
from quantpilot.short_term_strategy import StrategyFilter, StrategyScoreTerm, StrategySpec


@dataclass(slots=True)
class ShortTermVintageStats:
    total_return: float
    benchmark_return: float
    alpha_return: float
    cagr: float
    benchmark_cagr: float
    alpha_cagr: float
    volatility: float
    sharpe: float
    max_drawdown: float


@dataclass(slots=True)
class ShortTermVintageResult:
    entry_date: pd.Timestamp
    exit_date: pd.Timestamp
    holdings: pd.DataFrame
    daily_returns: pd.Series
    benchmark_returns: pd.Series
    stats: ShortTermVintageStats


@dataclass(slots=True)
class ShortTermSummary:
    metric: float
    average_total_return_30d: float
    median_total_return_30d: float
    worst_decile_return_30d: float
    best_rise_return_30d: float
    hit_rate: float
    average_alpha_30d: float
    average_sharpe: float
    chained_total_return: float
    chained_cagr: float
    chained_max_drawdown: float
    num_vintages: int


@dataclass(slots=True)
class ShortTermBacktestResult:
    strategy: StrategySpec
    vintages: list[ShortTermVintageResult]
    summary: ShortTermSummary
    chained_returns: pd.Series
    chained_equity_curve: pd.Series
    benchmark_equity_curve: pd.Series
    latest_live_portfolio: pd.DataFrame


def run_short_term_backtest(
    feature_bundle: ShortTermFeatureBundle,
    strategy: StrategySpec,
) -> ShortTermBacktestResult:
    vintages: list[ShortTermVintageResult] = []
    all_dates = feature_bundle.prices.index.get_level_values("date").unique().sort_values()
    returns_wide = feature_bundle.prices["returns"].unstack("symbol").sort_index()
    benchmark_returns = feature_bundle.benchmark["returns"].sort_index()

    for entry_date in feature_bundle.entry_dates:
        try:
            holdings = _build_portfolio_for_date(
                feature_panel=feature_bundle.feature_panel,
                entry_date=entry_date,
                strategy=strategy,
            )
        except KeyError:
            continue
        if holdings.empty:
            continue
        vintage = _evaluate_vintage(
            entry_date=entry_date,
            holdings=holdings,
            all_dates=all_dates,
            returns_wide=returns_wide,
            benchmark_returns=benchmark_returns,
            holding_days=strategy.holding_days,
        )
        if vintage is not None:
            vintages.append(vintage)

    latest_live_portfolio = _build_portfolio_for_date(
        feature_panel=feature_bundle.feature_panel,
        entry_date=feature_bundle.live_date,
        strategy=strategy,
    ).reset_index()
    latest_live_portfolio.insert(0, "date", feature_bundle.live_date)

    chained_returns = _build_chained_returns(vintages)
    benchmark_chain = benchmark_returns.reindex(chained_returns.index).fillna(0.0)
    chained_equity_curve = _equity_from_returns(chained_returns)
    benchmark_equity_curve = _equity_from_returns(benchmark_chain)
    summary = _summarize_vintages(vintages, chained_returns)
    return ShortTermBacktestResult(
        strategy=strategy,
        vintages=vintages,
        summary=summary,
        chained_returns=chained_returns,
        chained_equity_curve=chained_equity_curve,
        benchmark_equity_curve=benchmark_equity_curve,
        latest_live_portfolio=latest_live_portfolio,
    )


def _build_portfolio_for_date(
    feature_panel: pd.DataFrame,
    entry_date: pd.Timestamp,
    strategy: StrategySpec,
) -> pd.DataFrame:
    snapshot = feature_panel.xs(entry_date, level="date").copy()
    snapshot = snapshot.sort_index()
    if snapshot.empty:
        return pd.DataFrame(columns=["weight"]).rename_axis("symbol")

    eligible = (
        snapshot["market_cap"].ge(strategy.min_market_cap_inr)
        & snapshot[strategy.adv_feature].ge(strategy.min_adv_inr)
        & snapshot["close"].notna()
    )

    for item in strategy.filters:
        eligible &= _evaluate_filter(snapshot, item)

    eligible_snapshot = snapshot.loc[eligible].copy()
    if eligible_snapshot.empty:
        return pd.DataFrame(columns=["weight"]).rename_axis("symbol")

    score = pd.Series(0.0, index=eligible_snapshot.index, dtype=float)
    for term in strategy.score_terms:
        transformed = _apply_transform(eligible_snapshot[term.feature], term.transform)
        score = score.add(term.weight * transformed.fillna(0.0), fill_value=0.0)

    ranked = score.sort_values(ascending=False).head(strategy.portfolio_size)
    if ranked.empty:
        return pd.DataFrame(columns=["weight"]).rename_axis("symbol")
    weights = pd.DataFrame(
        {
            "weight": 1.0 / len(ranked),
            "score": ranked,
        },
        index=ranked.index,
    )
    weights.index.name = "symbol"
    return weights


def _evaluate_filter(snapshot: pd.DataFrame, item: StrategyFilter) -> pd.Series:
    left = snapshot[item.feature]
    if item.rhs_feature is not None:
        right = snapshot[item.rhs_feature]
    elif item.value is not None:
        right = pd.Series(float(item.value), index=snapshot.index)
    else:
        raise ValueError("Filter requires either value or rhs_feature.")

    if item.operator == ">":
        return left > right
    if item.operator == ">=":
        return left >= right
    if item.operator == "<":
        return left < right
    if item.operator == "<=":
        return left <= right
    raise ValueError(f"Unsupported filter operator: {item.operator}")


def _apply_transform(series: pd.Series, transform: str) -> pd.Series:
    if transform == "none":
        return series.astype(float)
    if transform == "rank":
        return series.rank(pct=True)
    if transform == "zscore":
        std = series.std(ddof=0)
        if std == 0 or np.isnan(std):
            return pd.Series(0.0, index=series.index)
        return (series - series.mean()) / std
    if transform == "abs":
        return series.abs()
    if transform == "log":
        return np.sign(series) * np.log1p(np.abs(series))
    raise ValueError(f"Unsupported score transform: {transform}")


def _evaluate_vintage(
    entry_date: pd.Timestamp,
    holdings: pd.DataFrame,
    all_dates: pd.DatetimeIndex,
    returns_wide: pd.DataFrame,
    benchmark_returns: pd.Series,
    holding_days: int,
) -> ShortTermVintageResult | None:
    start_pos = all_dates.searchsorted(entry_date, side="right")
    exit_pos = start_pos + holding_days - 1
    if exit_pos >= len(all_dates):
        return None

    hold_dates = all_dates[start_pos : exit_pos + 1]
    symbols = holdings.index.tolist()
    daily_returns = returns_wide.reindex(hold_dates)[symbols].mean(axis=1, skipna=True).fillna(0.0)
    benchmark_slice = benchmark_returns.reindex(hold_dates).fillna(0.0)
    stats = _compute_vintage_stats(daily_returns, benchmark_slice)
    return ShortTermVintageResult(
        entry_date=entry_date,
        exit_date=pd.Timestamp(hold_dates[-1]),
        holdings=holdings.copy(),
        daily_returns=daily_returns,
        benchmark_returns=benchmark_slice,
        stats=stats,
    )


def _compute_vintage_stats(
    daily_returns: pd.Series,
    benchmark_returns: pd.Series,
) -> ShortTermVintageStats:
    equity = _equity_from_returns(daily_returns)
    benchmark_equity = _equity_from_returns(benchmark_returns)
    total_return = float(equity.iloc[-1] - 1.0)
    benchmark_return = float(benchmark_equity.iloc[-1] - 1.0)
    cagr = _annualized_growth(equity)
    benchmark_cagr = _annualized_growth(benchmark_equity)
    volatility = float(daily_returns.std(ddof=0) * np.sqrt(252))
    sharpe = 0.0
    if daily_returns.std(ddof=0) > 0:
        sharpe = float(daily_returns.mean() / daily_returns.std(ddof=0) * np.sqrt(252))
    drawdown = equity / equity.cummax() - 1.0
    max_drawdown = float(abs(drawdown.min()))
    return ShortTermVintageStats(
        total_return=total_return,
        benchmark_return=benchmark_return,
        alpha_return=float(total_return - benchmark_return),
        cagr=float(cagr),
        benchmark_cagr=float(benchmark_cagr),
        alpha_cagr=float(cagr - benchmark_cagr),
        volatility=volatility,
        sharpe=sharpe,
        max_drawdown=max_drawdown,
    )


def _build_chained_returns(vintages: list[ShortTermVintageResult]) -> pd.Series:
    if not vintages:
        return pd.Series(dtype=float)
    aligned = pd.concat(
        [vintage.daily_returns.rename(f"v{idx}") for idx, vintage in enumerate(vintages)],
        axis=1,
    )
    return aligned.mean(axis=1, skipna=True).fillna(0.0).sort_index()


def _summarize_vintages(
    vintages: list[ShortTermVintageResult],
    chained_returns: pd.Series,
) -> ShortTermSummary:
    if not vintages:
        return ShortTermSummary(
            metric=0.0,
            average_total_return_30d=0.0,
            median_total_return_30d=0.0,
            worst_decile_return_30d=0.0,
            best_rise_return_30d=0.0,
            hit_rate=0.0,
            average_alpha_30d=0.0,
            average_sharpe=0.0,
            chained_total_return=0.0,
            chained_cagr=0.0,
            chained_max_drawdown=1.0,
            num_vintages=0,
        )

    total_returns = np.array([v.stats.total_return for v in vintages], dtype=float)
    alpha_returns = np.array([v.stats.alpha_return for v in vintages], dtype=float)
    sharpe_values = np.array([v.stats.sharpe for v in vintages], dtype=float)
    hit_rate = float(np.mean(total_returns > 0.0))
    worst_decile = float(np.nanpercentile(total_returns, 10))
    best_rise = float(np.nanmax(total_returns))
    downside_penalty = 1.0 + abs(min(worst_decile, 0.0))
    dispersion_penalty = 1.0 + float(np.nanstd(total_returns))
    metric = float(np.nanmean(total_returns) * max(hit_rate, 0.1) * (1.0 + np.nanmean(alpha_returns)))
    metric = metric / (downside_penalty * dispersion_penalty)

    chained_equity = _equity_from_returns(chained_returns)
    chained_total_return = float(chained_equity.iloc[-1] - 1.0) if not chained_equity.empty else 0.0
    chained_cagr = _annualized_growth(chained_equity)
    chained_drawdown = (
        float(abs((chained_equity / chained_equity.cummax() - 1.0).min()))
        if not chained_equity.empty
        else 1.0
    )
    return ShortTermSummary(
        metric=metric,
        average_total_return_30d=float(np.nanmean(total_returns)),
        median_total_return_30d=float(np.nanmedian(total_returns)),
        worst_decile_return_30d=worst_decile,
        best_rise_return_30d=best_rise,
        hit_rate=hit_rate,
        average_alpha_30d=float(np.nanmean(alpha_returns)),
        average_sharpe=float(np.nanmean(sharpe_values)),
        chained_total_return=chained_total_return,
        chained_cagr=float(chained_cagr),
        chained_max_drawdown=chained_drawdown,
        num_vintages=len(vintages),
    )


def _equity_from_returns(returns: pd.Series) -> pd.Series:
    if returns.empty:
        return pd.Series(dtype=float)
    return (1.0 + returns.fillna(0.0)).cumprod()


def _annualized_growth(equity_curve: pd.Series) -> float:
    if equity_curve.empty or len(equity_curve) < 2:
        return 0.0
    days = (equity_curve.index[-1] - equity_curve.index[0]).days
    if days <= 0:
        return 0.0
    return float(equity_curve.iloc[-1] ** (365.25 / days) - 1.0)
