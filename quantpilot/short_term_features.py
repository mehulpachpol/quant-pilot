from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quantpilot.data_loader import DailyMarketDataBundle

FEATURE_DESCRIPTIONS: dict[str, str] = {
    "adv_20": "20-day average traded value in INR.",
    "adv_63": "63-day average traded value in INR.",
    "momentum_5": "5-trading-day price return.",
    "momentum_10": "10-trading-day price return.",
    "momentum_20": "20-trading-day price return.",
    "momentum_63": "63-trading-day price return.",
    "momentum_120": "120-trading-day price return.",
    "momentum_252": "252-trading-day price return.",
    "volatility_10": "10-day realized volatility annualized.",
    "volatility_20": "20-day realized volatility annualized.",
    "volatility_60": "60-day realized volatility annualized.",
    "volatility_252": "252-day realized volatility annualized.",
    "ma_20": "20-day moving average of close.",
    "ma_50": "50-day moving average of close.",
    "ma_200": "200-day moving average of close.",
    "ma_20_over_ma_50": "Percent spread between ma_20 and ma_50.",
    "price_vs_ma_20": "Percent distance of close above/below ma_20.",
    "price_vs_ma_50": "Percent distance of close above/below ma_50.",
    "price_vs_ma_200": "Percent distance of close above/below ma_200.",
    "ma_50_over_ma_200": "Percent spread between ma_50 and ma_200.",
    "relative_volume_20": "Current volume divided by 20-day average volume.",
    "high_20": "Rolling 20-day high of close.",
    "low_20": "Rolling 20-day low of close.",
    "base_range_20": "20-day price range divided by 20-day low.",
    "high_63": "Rolling 63-day high of close.",
    "low_63": "Rolling 63-day low of close.",
    "high_126": "Rolling 126-day high of close.",
    "low_126": "Rolling 126-day low of close.",
    "distance_to_63d_high": "Percent distance of close from 63-day high.",
    "distance_to_126d_high": "Percent distance of close from 126-day high.",
    "drawdown_from_63d_high": "Positive fraction below the 63-day high.",
    "drawdown_from_126d_high": "Positive fraction below the 126-day high.",
    "rebound_from_20d_low": "Percent rebound from the 20-day low.",
    "rebound_from_63d_low": "Percent rebound from the 63-day low.",
    "momentum_acceleration_20_63": "20-day momentum minus 63-day momentum.",
    "positive_day_ratio_20": "Fraction of positive return days over last 20 sessions.",
    "volatility_ratio_10_60": "10-day volatility divided by 60-day volatility minus 1.",
    "volume_acceleration_10": "Current volume versus 10-day average volume minus 1.",
    "traded_value_ratio_20": "Current traded value versus 20-day average traded value minus 1.",
}


@dataclass(slots=True)
class ShortTermFeatureBundle:
    feature_panel: pd.DataFrame
    prices: pd.DataFrame
    benchmark: pd.DataFrame
    entry_dates: pd.DatetimeIndex
    live_date: pd.Timestamp


def build_short_term_feature_bundle(
    data: DailyMarketDataBundle,
    start_date: str,
    end_date: str | None,
    entry_frequency: str,
) -> ShortTermFeatureBundle:
    prices = data.prices.copy().sort_index()
    benchmark = data.benchmark.copy().sort_index()
    feature_panel = _build_feature_panel(prices)
    entry_dates = _build_entry_dates(
        trading_dates=prices.index.get_level_values("date").unique().sort_values(),
        start_date=start_date,
        end_date=end_date,
        frequency=entry_frequency,
    )
    live_date = _resolve_live_date(
        trading_dates=prices.index.get_level_values("date").unique().sort_values(),
        end_date=end_date,
    )
    return ShortTermFeatureBundle(
        feature_panel=feature_panel,
        prices=prices,
        benchmark=benchmark,
        entry_dates=entry_dates,
        live_date=live_date,
    )


def available_short_term_features() -> dict[str, str]:
    return dict(FEATURE_DESCRIPTIONS)


def _build_feature_panel(prices: pd.DataFrame) -> pd.DataFrame:
    frame = prices.reset_index().sort_values(["symbol", "date"]).copy()
    grouped = frame.groupby("symbol", observed=True)

    frame["adv_20"] = grouped["traded_value"].transform(
        lambda s: s.rolling(20, min_periods=10).mean()
    )
    frame["adv_63"] = grouped["traded_value"].transform(
        lambda s: s.rolling(63, min_periods=21).mean()
    )

    for window in (5, 10, 20, 63, 120, 252):
        frame[f"momentum_{window}"] = grouped["close"].transform(
            lambda s, periods=window: s / s.shift(periods) - 1.0
        )

    for window in (10, 20, 60, 252):
        frame[f"volatility_{window}"] = grouped["returns"].transform(
            lambda s, periods=window: s.rolling(periods, min_periods=max(5, periods // 3)).std()
        ) * np.sqrt(252)

    for window in (20, 50, 200):
        frame[f"ma_{window}"] = grouped["close"].transform(
            lambda s, periods=window: s.rolling(periods, min_periods=max(10, periods // 2)).mean()
        )
        frame[f"price_vs_ma_{window}"] = frame["close"] / frame[f"ma_{window}"] - 1.0

    frame["ma_20_over_ma_50"] = frame["ma_20"] / frame["ma_50"] - 1.0
    frame["ma_50_over_ma_200"] = frame["ma_50"] / frame["ma_200"] - 1.0
    frame["relative_volume_20"] = frame["volume"] / grouped["volume"].transform(
        lambda s: s.rolling(20, min_periods=10).mean()
    )

    for window in (20, 63, 126):
        frame[f"high_{window}"] = grouped["close"].transform(
            lambda s, periods=window: s.rolling(periods, min_periods=max(20, periods // 2)).max()
        )
        frame[f"low_{window}"] = grouped["close"].transform(
            lambda s, periods=window: s.rolling(periods, min_periods=max(20, periods // 2)).min()
        )
        if window >= 63:
            frame[f"distance_to_{window}d_high"] = frame["close"] / frame[f"high_{window}"] - 1.0

    frame["base_range_20"] = (frame["high_20"] - frame["low_20"]) / frame["low_20"]
    frame["drawdown_from_63d_high"] = 1.0 - frame["close"] / frame["high_63"]
    frame["drawdown_from_126d_high"] = 1.0 - frame["close"] / frame["high_126"]
    frame["rebound_from_20d_low"] = frame["close"] / frame["low_20"] - 1.0
    frame["rebound_from_63d_low"] = frame["close"] / frame["low_63"] - 1.0

    frame["positive_day_ratio_20"] = grouped["returns"].transform(
        lambda s: (s > 0).astype(float).rolling(20, min_periods=10).mean()
    )
    frame["momentum_acceleration_20_63"] = frame["momentum_20"] - frame["momentum_63"]
    frame["volatility_ratio_10_60"] = frame["volatility_10"] / frame["volatility_60"] - 1.0
    frame["volume_acceleration_10"] = frame["volume"] / grouped["volume"].transform(
        lambda s: s.rolling(10, min_periods=5).mean()
    ) - 1.0
    frame["traded_value_ratio_20"] = frame["traded_value"] / grouped["traded_value"].transform(
        lambda s: s.rolling(20, min_periods=10).mean()
    ) - 1.0

    return frame.set_index(["date", "symbol"]).sort_index()


def _build_entry_dates(
    trading_dates: pd.DatetimeIndex,
    start_date: str,
    end_date: str | None,
    frequency: str,
) -> pd.DatetimeIndex:
    start = pd.Timestamp(start_date)
    stop = pd.Timestamp(end_date) if end_date else trading_dates.max()
    if frequency.upper() == "M":
        anchors = pd.date_range(start=start, end=stop, freq="BME")
    elif frequency.upper() == "W":
        anchors = pd.date_range(start=start, end=stop, freq="W-FRI")
    elif frequency.upper() == "Q":
        anchors = pd.date_range(start=start, end=stop, freq="BQE-DEC")
    else:
        raise ValueError(f"Unsupported entry frequency: {frequency}")

    resolved: list[pd.Timestamp] = []
    for anchor in anchors:
        eligible = trading_dates[trading_dates <= anchor]
        if len(eligible) == 0:
            continue
        resolved.append(pd.Timestamp(eligible.max()))
    return pd.DatetimeIndex(sorted(set(resolved)))


def _resolve_live_date(
    trading_dates: pd.DatetimeIndex,
    end_date: str | None,
) -> pd.Timestamp:
    if end_date is None:
        return pd.Timestamp(trading_dates.max())
    eligible = trading_dates[trading_dates <= pd.Timestamp(end_date)]
    if len(eligible) == 0:
        raise ValueError("No trading dates are available before the requested end date.")
    return pd.Timestamp(eligible.max())
