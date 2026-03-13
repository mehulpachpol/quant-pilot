from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from quantpilot.config import ResearchConfig


PRICE_REQUIRED_COLUMNS = {"date", "symbol", "close", "volume", "market_cap"}
FUNDAMENTAL_REQUIRED_COLUMNS = {
    "symbol",
    "report_date",
    "available_date",
    "revenue",
    "ebitda",
    "net_income",
    "eps",
    "free_cash_flow",
    "total_debt",
    "equity",
    "total_assets",
    "capex",
    "shares_outstanding",
}
BENCHMARK_REQUIRED_COLUMNS = {"date", "close"}


@dataclass(slots=True)
class MarketDataBundle:
    prices: pd.DataFrame
    fundamentals: pd.DataFrame
    benchmark: pd.DataFrame
    feature_panel: pd.DataFrame
    rebalance_dates: pd.DatetimeIndex
    universe_symbols: list[str]


@dataclass(slots=True)
class DailyMarketDataBundle:
    prices: pd.DataFrame
    fundamentals: pd.DataFrame
    benchmark: pd.DataFrame
    universe_symbols: list[str]


def load_market_data(config: ResearchConfig) -> MarketDataBundle:
    if config.data.use_synthetic_data:
        prices, fundamentals, benchmark = generate_synthetic_data(
            start_date=config.backtest.start_date,
            end_date=config.backtest.end_date,
            n_stocks=config.data.synthetic_stocks,
            seed=config.search.random_seed,
        )
    else:
        prices = _load_table(config.data.data_dir, config.data.prices_filename)
        fundamentals = _load_table(
            config.data.data_dir,
            config.data.fundamentals_filename,
        )
        benchmark = _load_table(config.data.data_dir, config.data.benchmark_filename)
        _validate_columns(prices, PRICE_REQUIRED_COLUMNS, "prices")
        _validate_columns(fundamentals, FUNDAMENTAL_REQUIRED_COLUMNS, "fundamentals")
        _validate_columns(benchmark, BENCHMARK_REQUIRED_COLUMNS, "benchmark")

    prices = _prepare_prices(prices)
    fundamentals = _prepare_fundamentals(fundamentals)
    benchmark = _prepare_benchmark(benchmark)

    static_universe = None
    if not config.data.use_synthetic_data:
        static_universe = _load_universe_symbols(
            config.data.data_dir,
            config.data.universe_filename,
        )
    if static_universe is not None:
        prices = prices[prices.index.get_level_values("symbol").isin(static_universe)]
        fundamentals = fundamentals[
            fundamentals.index.get_level_values("symbol").isin(static_universe)
        ]

    rebalance_dates = _build_rebalance_dates(
        trading_dates=prices.index.get_level_values("date").unique().sort_values(),
        start_date=config.backtest.start_date,
        end_date=config.backtest.end_date,
    )
    feature_panel = _build_feature_panel(prices, fundamentals, rebalance_dates, config)
    feature_panel = feature_panel.sort_index()
    universe_symbols = (
        feature_panel.loc[feature_panel["is_eligible"]]
        .index.get_level_values("symbol")
        .unique()
        .tolist()
    )
    return MarketDataBundle(
        prices=prices,
        fundamentals=fundamentals,
        benchmark=benchmark,
        feature_panel=feature_panel,
        rebalance_dates=rebalance_dates,
        universe_symbols=sorted(universe_symbols),
    )


def load_daily_market_data(config: ResearchConfig) -> DailyMarketDataBundle:
    if config.data.use_synthetic_data:
        prices, fundamentals, benchmark = generate_synthetic_data(
            start_date=config.backtest.start_date,
            end_date=config.backtest.end_date,
            n_stocks=config.data.synthetic_stocks,
            seed=config.search.random_seed,
        )
    else:
        prices = _load_table(config.data.data_dir, config.data.prices_filename)
        fundamentals = _load_table(
            config.data.data_dir,
            config.data.fundamentals_filename,
        )
        benchmark = _load_table(config.data.data_dir, config.data.benchmark_filename)
        _validate_columns(prices, PRICE_REQUIRED_COLUMNS, "prices")
        _validate_columns(fundamentals, FUNDAMENTAL_REQUIRED_COLUMNS, "fundamentals")
        _validate_columns(benchmark, BENCHMARK_REQUIRED_COLUMNS, "benchmark")

    prices = _prepare_prices(prices)
    fundamentals = _prepare_fundamentals(fundamentals)
    benchmark = _prepare_benchmark(benchmark)

    static_universe = None
    if not config.data.use_synthetic_data:
        static_universe = _load_universe_symbols(
            config.data.data_dir,
            config.data.universe_filename,
        )
    if static_universe is not None:
        prices = prices[prices.index.get_level_values("symbol").isin(static_universe)]
        fundamentals = fundamentals[
            fundamentals.index.get_level_values("symbol").isin(static_universe)
        ]
        universe_symbols = sorted(static_universe)
    else:
        universe_symbols = (
            prices.index.get_level_values("symbol").unique().astype(str).tolist()
        )

    return DailyMarketDataBundle(
        prices=prices,
        fundamentals=fundamentals,
        benchmark=benchmark,
        universe_symbols=sorted(universe_symbols),
    )


def _load_table(data_dir: Path, filename: str) -> pd.DataFrame:
    path = data_dir / filename
    candidates = [path, path.with_suffix(".csv"), path.with_suffix(".parquet")]
    for candidate in candidates:
        if candidate.exists():
            return _read_table(candidate)
    raise FileNotFoundError(f"Could not find {filename} in {data_dir}")


def _read_table(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    raise ValueError(f"Unsupported file extension for {path}")


def _validate_columns(frame: pd.DataFrame, required: set[str], name: str) -> None:
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"{name} is missing required columns: {sorted(missing)}")


def _prepare_prices(prices: pd.DataFrame) -> pd.DataFrame:
    frame = prices.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.sort_values(["symbol", "date"])
    frame["traded_value"] = frame["close"] * frame["volume"]
    frame["returns"] = frame.groupby("symbol", observed=True)["close"].pct_change()
    frame["adv_63"] = (
        frame.groupby("symbol", observed=True)["traded_value"]
        .transform(lambda s: s.rolling(63, min_periods=21).mean())
    )
    frame["volatility_252"] = (
        frame.groupby("symbol", observed=True)["returns"]
        .transform(lambda s: s.rolling(252, min_periods=63).std())
        * np.sqrt(252)
    )
    frame["momentum_63"] = (
        frame.groupby("symbol", observed=True)["close"].transform(
            lambda s: s / s.shift(63) - 1.0
        )
    )
    frame["momentum_252"] = (
        frame.groupby("symbol", observed=True)["close"].transform(
            lambda s: s / s.shift(252) - 1.0
        )
    )
    return frame.set_index(["date", "symbol"]).sort_index()


def _prepare_fundamentals(fundamentals: pd.DataFrame) -> pd.DataFrame:
    frame = fundamentals.copy()
    frame["report_date"] = pd.to_datetime(frame["report_date"])
    frame["available_date"] = pd.to_datetime(frame["available_date"])
    frame = frame.sort_values(["symbol", "available_date"])
    return frame.set_index(["available_date", "symbol"]).sort_index()


def _prepare_benchmark(benchmark: pd.DataFrame) -> pd.DataFrame:
    frame = benchmark.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.sort_values("date")
    frame["returns"] = frame["close"].pct_change()
    return frame.set_index("date").sort_index()


def _load_universe_symbols(data_dir: Path, filename: str) -> set[str] | None:
    path = data_dir / filename
    candidates = [path, path.with_suffix(".csv"), path.with_suffix(".parquet")]
    for candidate in candidates:
        if candidate.exists():
            frame = _read_table(candidate)
            if "symbol" not in frame.columns:
                raise ValueError("universe file must contain a symbol column")
            return set(frame["symbol"].astype(str).tolist())
    return None


def _build_rebalance_dates(
    trading_dates: pd.DatetimeIndex,
    start_date: str,
    end_date: str | None,
) -> pd.DatetimeIndex:
    start = pd.Timestamp(start_date)
    stop = pd.Timestamp(end_date) if end_date else trading_dates.max()
    quarter_ends = pd.date_range(start=start, end=stop, freq="QE-DEC")
    resolved_dates: list[pd.Timestamp] = []
    for quarter_end in quarter_ends:
        eligible = trading_dates[trading_dates <= quarter_end]
        if len(eligible) == 0:
            continue
        resolved_dates.append(eligible.max())
    return pd.DatetimeIndex(sorted(set(resolved_dates)))


def _build_feature_panel(
    prices: pd.DataFrame,
    fundamentals: pd.DataFrame,
    rebalance_dates: pd.DatetimeIndex,
    config: ResearchConfig,
) -> pd.DataFrame:
    price_snapshot = (
        prices.loc[(rebalance_dates, slice(None)), :]
        .reset_index()
        .rename(columns={"date": "rebalance_date"})
        .sort_values(["symbol", "rebalance_date"])
    )
    fundamentals_reset = (
        fundamentals.reset_index()
        .sort_values(["symbol", "available_date"])
        .rename(columns={"available_date": "fund_available_date"})
    )
    merged_frames: list[pd.DataFrame] = []
    for symbol, price_group in price_snapshot.groupby("symbol", observed=True):
        left = price_group.sort_values("rebalance_date")
        right = fundamentals_reset.loc[
            fundamentals_reset["symbol"] == symbol
        ].sort_values("fund_available_date")
        if right.empty:
            merged_frames.append(left)
            continue
        merged = pd.merge_asof(
            left,
            right.drop(columns=["symbol"]),
            left_on="rebalance_date",
            right_on="fund_available_date",
            direction="backward",
            allow_exact_matches=True,
        )
        merged_frames.append(merged)
    merged = pd.concat(merged_frames, ignore_index=True)
    merged = merged.rename(columns={"report_date": "fund_report_date"})
    merged = _derive_metrics(merged)
    merged["is_eligible"] = (
        merged["market_cap"].ge(config.universe.min_market_cap_inr)
        & merged["adv_63"].ge(config.universe.min_adv_inr)
        & merged["close"].notna()
    )
    panel = merged.set_index(["rebalance_date", "symbol"]).sort_index()
    panel = _add_panel_time_features(panel)
    panel.index = panel.index.set_names(["date", "symbol"])
    return panel


def _derive_metrics(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    cash = result["cash"] if "cash" in result.columns else pd.Series(0.0, index=result.index)
    if "invested_capital" in result.columns:
        invested_capital = result["invested_capital"]
    else:
        invested_capital = (
            result["equity"].fillna(0.0)
            + result["total_debt"].fillna(0.0)
            - cash.fillna(0.0)
        )
    ebit = result["ebit"] if "ebit" in result.columns else result["ebitda"]

    result["enterprise_value"] = (
        result["market_cap"] + result["total_debt"].fillna(0.0) - cash.fillna(0.0)
    )
    result["pe"] = _safe_divide(result["market_cap"], result["net_income"])
    result["ev_ebitda"] = _safe_divide(result["enterprise_value"], result["ebitda"])
    result["pb"] = _safe_divide(result["market_cap"], result["equity"])
    result["fcf_yield"] = _safe_divide(result["free_cash_flow"], result["market_cap"])
    result["roic"] = _safe_divide(ebit, invested_capital)
    result["roe"] = _safe_divide(result["net_income"], result["equity"])
    result["debt_ebitda"] = _safe_divide(result["total_debt"], result["ebitda"])
    result["ebitda_margin"] = _safe_divide(result["ebitda"], result["revenue"])
    result["net_margin"] = _safe_divide(result["net_income"], result["revenue"])
    result["asset_turnover"] = _safe_divide(result["revenue"], result["total_assets"])
    result["price_to_sales"] = _safe_divide(result["market_cap"], result["revenue"])
    result["price_to_fcf"] = _safe_divide(result["market_cap"], result["free_cash_flow"])
    return result


def _add_panel_time_features(panel: pd.DataFrame) -> pd.DataFrame:
    result = panel.copy()
    for column in [
        "revenue",
        "eps",
        "ebitda_margin",
        "net_income",
        "free_cash_flow",
        "roic",
        "roe",
    ]:
        if column not in result.columns:
            continue
        grouped = result.groupby(level="symbol", observed=True)[column]
        result[f"{column}_growth_1y"] = grouped.pct_change(4, fill_method=None)
        result[f"{column}_delta_1y"] = grouped.diff(4)
    result["revenue_growth"] = result.get("revenue_growth_1y")
    result["eps_growth"] = result.get("eps_growth_1y")
    result["margin_expansion"] = result.get("ebitda_margin_delta_1y")
    return result


def _safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    denom = denominator.replace(0, np.nan)
    return numerator.astype(float) / denom.astype(float)


def generate_synthetic_data(
    start_date: str,
    end_date: str | None,
    n_stocks: int,
    seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    start = pd.Timestamp(start_date)
    stop = pd.Timestamp(end_date) if end_date else pd.Timestamp("2025-12-31")
    dates = pd.bdate_range(start, stop)
    statement_dates = pd.date_range(start=start, end=stop, freq="QE-DEC")
    symbols = [f"IND{idx:04d}" for idx in range(1, n_stocks + 1)]

    price_frames: list[pd.DataFrame] = []
    fund_frames: list[pd.DataFrame] = []
    benchmark_returns = np.zeros(len(dates), dtype=float)

    for symbol in symbols:
        quality = rng.normal(0.0, 1.0)
        value = rng.normal(0.0, 1.0)
        growth = rng.normal(0.0, 1.0)
        leverage = rng.normal(0.0, 1.0)
        size = rng.uniform(2.0, 4.0)

        shares = rng.uniform(20_000_000, 800_000_000)
        initial_price = rng.uniform(40.0, 1200.0)
        base_drift = (
            0.00022
            + 0.00008 * quality
            + 0.00006 * value
            + 0.00007 * growth
            - 0.00005 * leverage
        )
        volatility = 0.012 + 0.004 * abs(leverage)
        residual_noise = rng.normal(0.0, volatility, size=len(dates))
        cyclical = 0.0015 * np.sin(np.linspace(0, 10 * np.pi, len(dates)) + rng.random())
        daily_returns = base_drift + cyclical + residual_noise
        benchmark_returns += daily_returns / max(n_stocks, 1)
        close = initial_price * np.exp(np.cumsum(daily_returns))
        volume = rng.lognormal(mean=11.3 + 0.2 * size, sigma=0.45, size=len(dates))
        market_cap = close * shares
        price_frames.append(
            pd.DataFrame(
                {
                    "date": dates,
                    "symbol": symbol,
                    "close": close,
                    "volume": volume,
                    "market_cap": market_cap,
                }
            )
        )

        revenue_level = rng.uniform(6_000_000_000, 160_000_000_000)
        margin = 0.08 + 0.05 * quality
        asset_base = revenue_level * rng.uniform(0.8, 1.8)
        debt_ratio = max(0.02, 0.25 + 0.12 * leverage)
        for report_date in statement_dates:
            seasonal = 1.0 + 0.06 * np.sin(report_date.quarter / 4 * 2 * np.pi)
            growth_shock = 1.0 + 0.03 * growth + rng.normal(0.0, 0.04)
            revenue_level *= max(0.85, growth_shock)
            revenue = revenue_level * seasonal
            ebitda_margin = max(0.03, margin + rng.normal(0.0, 0.01))
            ebitda = revenue * ebitda_margin
            net_income = ebitda * max(0.35, 0.68 - 0.12 * debt_ratio + 0.05 * quality)
            free_cash_flow = net_income * max(0.6, 1.1 + 0.08 * value - 0.05 * growth)
            total_debt = asset_base * debt_ratio
            equity = asset_base - total_debt
            total_assets = asset_base * (1.0 + rng.normal(0.0, 0.03))
            capex = revenue * max(0.015, 0.05 + 0.02 * growth)
            eps = net_income / shares
            cash = total_assets * max(0.02, 0.09 + 0.03 * value)
            ebit = ebitda - capex * 0.35
            fund_frames.append(
                pd.DataFrame(
                    {
                        "symbol": [symbol],
                        "report_date": [report_date],
                        "available_date": [report_date + pd.Timedelta(days=45)],
                        "revenue": [revenue],
                        "ebitda": [ebitda],
                        "net_income": [net_income],
                        "eps": [eps],
                        "free_cash_flow": [free_cash_flow],
                        "total_debt": [total_debt],
                        "equity": [equity],
                        "total_assets": [total_assets],
                        "capex": [capex],
                        "shares_outstanding": [shares],
                        "cash": [cash],
                        "ebit": [ebit],
                    }
                )
            )
            asset_base *= max(0.95, 1.0 + 0.02 * growth + rng.normal(0.0, 0.03))

    benchmark_close = 1000.0 * np.exp(np.cumsum(benchmark_returns))
    benchmark = pd.DataFrame({"date": dates, "close": benchmark_close})
    prices = pd.concat(price_frames, ignore_index=True)
    fundamentals = pd.concat(fund_frames, ignore_index=True)
    return prices, fundamentals, benchmark
