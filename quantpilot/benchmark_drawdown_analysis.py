from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(slots=True)
class BenchmarkDrawdownAnalysis:
    threshold: float
    min_no_new_high_days: int
    ath_periods: pd.DataFrame
    drought_episodes: pd.DataFrame
    summary: dict[str, object]


def analyze_benchmark_drawdowns(
    data_dir: Path,
    output_dir: Path,
    threshold: float = 0.05,
    min_no_new_high_days: int = 150,
    top_n: int = 10,
) -> BenchmarkDrawdownAnalysis:
    benchmark_path = data_dir / "benchmark.parquet"
    benchmark = pd.read_parquet(benchmark_path).sort_values("date").reset_index(drop=True)
    benchmark["date"] = pd.to_datetime(benchmark["date"])

    ath_periods = _build_ath_periods(benchmark, threshold)
    drought_episodes = ath_periods.loc[
        ath_periods["days_to_next_ath"].fillna(np.inf) >= min_no_new_high_days
    ].sort_values("days_to_plus_threshold", ascending=False)

    output_dir.mkdir(parents=True, exist_ok=True)
    ath_periods.to_csv(output_dir / "nifty_ath_plus_threshold_periods.csv", index=False)
    drought_episodes.head(top_n).to_csv(
        output_dir / "nifty_longest_drawdown_episodes.csv",
        index=False,
    )

    summary = {
        "benchmark_path": str(benchmark_path),
        "threshold": threshold,
        "min_no_new_high_days": min_no_new_high_days,
        "top_n": top_n,
        "top_episodes": drought_episodes.head(top_n).to_dict(orient="records"),
    }
    (output_dir / "nifty_drawdown_summary.json").write_text(
        json.dumps(summary, indent=2, default=str),
        encoding="utf-8",
    )
    return BenchmarkDrawdownAnalysis(
        threshold=threshold,
        min_no_new_high_days=min_no_new_high_days,
        ath_periods=ath_periods,
        drought_episodes=drought_episodes,
        summary=summary,
    )


def _build_ath_periods(benchmark: pd.DataFrame, threshold: float) -> pd.DataFrame:
    closes = benchmark["close"].to_numpy(dtype=float)
    dates = benchmark["date"].to_numpy()
    records: list[dict[str, object]] = []

    max_so_far = -np.inf
    ath_indices: list[int] = []
    for idx, close in enumerate(closes):
        if close > max_so_far:
            ath_indices.append(idx)
            max_so_far = close

    ath_dates = benchmark.loc[ath_indices, "date"].reset_index(drop=True)

    for order, idx in enumerate(ath_indices):
        peak_close = float(closes[idx])
        peak_date = pd.Timestamp(dates[idx])
        target_close = peak_close * (1.0 + threshold)

        future_hits = np.where(closes[idx + 1 :] >= target_close)[0]
        if len(future_hits) == 0:
            achieved_idx = None
            achieved_date = pd.NaT
            achieved_close = np.nan
            days_to_plus_threshold = int((pd.Timestamp(dates[-1]) - peak_date).days)
            search_stop = len(closes)
        else:
            achieved_idx = idx + 1 + int(future_hits[0])
            achieved_date = pd.Timestamp(dates[achieved_idx])
            achieved_close = float(closes[achieved_idx])
            days_to_plus_threshold = int((achieved_date - peak_date).days)
            search_stop = achieved_idx + 1

        next_ath_date = ath_dates.iloc[order + 1] if order + 1 < len(ath_dates) else pd.NaT
        days_to_next_ath = (
            int((next_ath_date - peak_date).days) if pd.notna(next_ath_date) else np.nan
        )

        trough_window = closes[idx:search_stop]
        trough_offset = int(np.argmin(trough_window))
        trough_idx = idx + trough_offset
        trough_close = float(closes[trough_idx])
        max_drawdown = float(trough_close / peak_close - 1.0)

        records.append(
            {
                "peak_date": peak_date,
                "peak_close": peak_close,
                "next_ath_date": next_ath_date,
                "days_to_next_ath": days_to_next_ath,
                "target_close": target_close,
                "achieved_date": achieved_date,
                "achieved_close": achieved_close,
                "days_to_plus_threshold": days_to_plus_threshold,
                "trough_date": pd.Timestamp(dates[trough_idx]),
                "trough_close": trough_close,
                "max_drawdown_pct": max_drawdown,
            }
        )

    return pd.DataFrame(records).sort_values("days_to_plus_threshold", ascending=False)
