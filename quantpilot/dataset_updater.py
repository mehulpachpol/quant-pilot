from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd

from quantpilot.dataset_builder import (
    DatasetBuildConfig,
    _attach_market_cap,
    _download_benchmark,
    _download_prices,
    _import_yfinance,
)


@dataclass(slots=True)
class DatasetUpdateConfig:
    data_dir: Path = Path("data")
    end_date: str | None = None
    benchmark_symbol: str = "^NSEI"
    price_batch_size: int = 40
    pause_seconds: float = 0.2
    lookback_buffer_days: int = 7


@dataclass(slots=True)
class DatasetUpdateReport:
    data_dir: str
    start_date_used: str
    end_date_used: str
    previous_price_date: str
    updated_price_date: str
    previous_benchmark_date: str
    updated_benchmark_date: str
    price_rows_added: int
    benchmark_rows_added: int


def update_dataset(config: DatasetUpdateConfig) -> DatasetUpdateReport:
    data_dir = Path(config.data_dir)
    prices_path = data_dir / "prices.parquet"
    benchmark_path = data_dir / "benchmark.parquet"
    universe_path = data_dir / "universe.parquet"
    fundamentals_path = data_dir / "fundamentals.parquet"

    if not prices_path.exists() or not benchmark_path.exists() or not universe_path.exists():
        raise RuntimeError(
            "Dataset update requires existing prices.parquet, benchmark.parquet, and universe.parquet. "
            "Run `python -m quantpilot build-dataset --output-dir data` first."
        )

    prices = pd.read_parquet(prices_path).sort_values(["symbol", "date"]).reset_index(drop=True)
    benchmark = pd.read_parquet(benchmark_path).sort_values("date").reset_index(drop=True)
    universe = pd.read_parquet(universe_path).sort_values("symbol").reset_index(drop=True)
    fundamentals = (
        pd.read_parquet(fundamentals_path).sort_values(["symbol", "available_date"]).reset_index(drop=True)
        if fundamentals_path.exists()
        else pd.DataFrame(columns=["symbol", "available_date", "shares_outstanding"])
    )

    previous_price_date = pd.Timestamp(prices["date"].max())
    previous_benchmark_date = pd.Timestamp(benchmark["date"].max())
    latest_existing = max(previous_price_date, previous_benchmark_date)
    target_end = pd.Timestamp(config.end_date) if config.end_date else pd.Timestamp.today().normalize()
    start_date = (latest_existing - pd.Timedelta(days=config.lookback_buffer_days)).normalize()

    yf = _import_yfinance()
    download_config = DatasetBuildConfig(
        output_dir=data_dir,
        start_date=str(start_date.date()),
        end_date=str(target_end.date()),
        benchmark_symbol=config.benchmark_symbol,
        price_batch_size=config.price_batch_size,
        pause_seconds=config.pause_seconds,
    )

    new_prices = _download_prices(yf, universe, download_config)
    new_benchmark = _download_benchmark(yf, download_config)
    share_proxy = _build_share_proxy(prices, fundamentals)
    new_prices = _attach_market_cap(new_prices, share_proxy)

    merged_prices = _merge_prices(prices, new_prices)
    merged_benchmark = _merge_benchmark(benchmark, new_benchmark)

    merged_prices.to_parquet(prices_path, index=False)
    merged_benchmark.to_parquet(benchmark_path, index=False)
    _update_manifest(
        data_dir=data_dir,
        report_fields={
            "last_incremental_update_utc": datetime.now(timezone.utc).isoformat(),
            "incremental_start_date": str(start_date.date()),
            "incremental_end_date": str(target_end.date()),
            "latest_price_date": str(pd.Timestamp(merged_prices["date"].max()).date()),
            "latest_benchmark_date": str(pd.Timestamp(merged_benchmark["date"].max()).date()),
        },
    )

    return DatasetUpdateReport(
        data_dir=str(data_dir),
        start_date_used=str(start_date.date()),
        end_date_used=str(target_end.date()),
        previous_price_date=str(previous_price_date.date()),
        updated_price_date=str(pd.Timestamp(merged_prices["date"].max()).date()),
        previous_benchmark_date=str(previous_benchmark_date.date()),
        updated_benchmark_date=str(pd.Timestamp(merged_benchmark["date"].max()).date()),
        price_rows_added=max(len(merged_prices) - len(prices), 0),
        benchmark_rows_added=max(len(merged_benchmark) - len(benchmark), 0),
    )


def _build_share_proxy(prices: pd.DataFrame, fundamentals: pd.DataFrame) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []

    if not fundamentals.empty and {"symbol", "available_date", "shares_outstanding"}.issubset(fundamentals.columns):
        fundamental_shares = fundamentals[["symbol", "available_date", "shares_outstanding"]].copy()
        fundamental_shares = fundamental_shares.rename(columns={"available_date": "date"})
        fundamental_shares["date"] = pd.to_datetime(fundamental_shares["date"], errors="coerce")
        frames.append(fundamental_shares.dropna(subset=["date", "shares_outstanding"]))

    inferred = prices.copy()
    inferred["date"] = pd.to_datetime(inferred["date"], errors="coerce")
    inferred["shares_outstanding"] = inferred["market_cap"] / inferred["close"].replace(0, pd.NA)
    inferred = inferred.dropna(subset=["date", "shares_outstanding"])
    if not inferred.empty:
        inferred = (
            inferred.sort_values(["symbol", "date"])
            .groupby("symbol", as_index=False)
            .tail(1)[["symbol", "date", "shares_outstanding"]]
        )
        frames.append(inferred)

    if not frames:
        return pd.DataFrame(columns=["symbol", "date", "shares_outstanding"])

    share_proxy = pd.concat(frames, ignore_index=True).sort_values(["symbol", "date"])
    share_proxy = share_proxy.drop_duplicates(subset=["symbol", "date"], keep="last")
    return share_proxy.reset_index(drop=True)


def _merge_prices(existing: pd.DataFrame, incremental: pd.DataFrame) -> pd.DataFrame:
    merged = pd.concat([existing, incremental], ignore_index=True)
    merged["date"] = pd.to_datetime(merged["date"], errors="coerce")
    merged = merged.dropna(subset=["date", "symbol", "close"])
    merged = merged.sort_values(["symbol", "date"]).drop_duplicates(
        subset=["date", "symbol"], keep="last"
    )
    return merged.reset_index(drop=True)


def _merge_benchmark(existing: pd.DataFrame, incremental: pd.DataFrame) -> pd.DataFrame:
    merged = pd.concat([existing, incremental], ignore_index=True)
    merged["date"] = pd.to_datetime(merged["date"], errors="coerce")
    merged = merged.dropna(subset=["date", "close"])
    merged = merged.sort_values("date").drop_duplicates(subset=["date"], keep="last")
    return merged.reset_index(drop=True)


def _update_manifest(data_dir: Path, report_fields: dict[str, object]) -> None:
    manifest_path = data_dir / "dataset_manifest.json"
    if manifest_path.exists():
        try:
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            payload = {}
    else:
        payload = {}
    payload.setdefault("updates", {})
    payload["updates"].update(report_fields)
    manifest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
