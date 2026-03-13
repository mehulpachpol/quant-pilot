from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(slots=True)
class BenchmarkCorrectionAnalysis:
    correction_threshold: float
    rebound_confirmation: float
    corrections: pd.DataFrame
    summary: dict[str, object]


def analyze_benchmark_corrections(
    data_dir: Path,
    output_dir: Path,
    correction_threshold: float = 0.10,
    rebound_confirmation: float = 0.05,
    top_n: int = 10,
) -> BenchmarkCorrectionAnalysis:
    benchmark = pd.read_parquet(data_dir / "benchmark.parquet").sort_values("date").reset_index(drop=True)
    benchmark["date"] = pd.to_datetime(benchmark["date"])

    corrections = _find_corrections(
        benchmark=benchmark,
        correction_threshold=correction_threshold,
        rebound_confirmation=rebound_confirmation,
    )
    ranked = corrections.sort_values(
        ["trading_days_peak_to_trough", "days_peak_to_trough", "drop_pct"],
        ascending=[True, True, True],
    ).reset_index(drop=True)

    output_dir.mkdir(parents=True, exist_ok=True)
    ranked.to_csv(output_dir / "nifty_correction_episodes.csv", index=False)
    ranked.head(top_n).to_csv(output_dir / "nifty_fastest_corrections.csv", index=False)

    summary = {
        "correction_threshold": correction_threshold,
        "rebound_confirmation": rebound_confirmation,
        "top_n": top_n,
        "top_episodes": ranked.head(top_n).to_dict(orient="records"),
    }
    (output_dir / "nifty_correction_summary.json").write_text(
        json.dumps(summary, indent=2, default=str),
        encoding="utf-8",
    )
    return BenchmarkCorrectionAnalysis(
        correction_threshold=correction_threshold,
        rebound_confirmation=rebound_confirmation,
        corrections=ranked,
        summary=summary,
    )


def _find_corrections(
    benchmark: pd.DataFrame,
    correction_threshold: float,
    rebound_confirmation: float,
) -> pd.DataFrame:
    closes = benchmark["close"].to_numpy(dtype=float)
    dates = pd.to_datetime(benchmark["date"]).to_numpy()

    corrections: list[dict[str, object]] = []
    peak_idx = 0
    peak_close = closes[0]
    correction_active = False
    trough_idx = 0
    trough_close = closes[0]

    for idx in range(1, len(benchmark)):
        close = closes[idx]
        if not correction_active:
            if close > peak_close:
                peak_idx = idx
                peak_close = close
                continue
            drawdown = 1.0 - close / peak_close
            if drawdown >= correction_threshold:
                correction_active = True
                trough_idx = idx
                trough_close = close
            continue

        if close < trough_close:
            trough_idx = idx
            trough_close = close

        rebound = close / trough_close - 1.0
        if rebound < rebound_confirmation:
            continue

        ret_30d = _forward_return(closes, trough_idx, 30)
        ret_60d = _forward_return(closes, trough_idx, 60)
        corrections.append(
            {
                "peak_date": pd.Timestamp(dates[peak_idx]),
                "peak_close": float(peak_close),
                "trough_date": pd.Timestamp(dates[trough_idx]),
                "trough_close": float(trough_close),
                "drop_pct": float(trough_close / peak_close - 1.0),
                "days_peak_to_trough": int((pd.Timestamp(dates[trough_idx]) - pd.Timestamp(dates[peak_idx])).days),
                "trading_days_peak_to_trough": int(trough_idx - peak_idx),
                "confirm_rebound_date": pd.Timestamp(dates[idx]),
                "days_trough_to_confirm": int((pd.Timestamp(dates[idx]) - pd.Timestamp(dates[trough_idx])).days),
                "forward_30d_return": ret_30d,
                "forward_60d_return": ret_60d,
            }
        )
        peak_idx = idx
        peak_close = close
        correction_active = False
        trough_idx = idx
        trough_close = close

    return pd.DataFrame(corrections)


def _forward_return(closes: np.ndarray, start_idx: int, trading_days: int) -> float:
    target_idx = start_idx + trading_days
    if target_idx >= len(closes):
        return float("nan")
    return float(closes[target_idx] / closes[start_idx] - 1.0)
