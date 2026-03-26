from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np
import pandas as pd


REQUIRED_FUNDAMENTAL_FIELDS = [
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
]


@dataclass(slots=True)
class ExpandFundamentalsConfig:
    data_dir: Path = Path("data")
    quarters: int = 50
    fiscal_quarter_freq: str = "Q-MAR"
    fundamental_lag_days: int = 45
    backup: bool = True
    coverage_report: bool = True


@dataclass(slots=True)
class ExpandFundamentalsReport:
    data_dir: str
    quarters: int
    symbols: int
    rows_before: int
    rows_after: int
    last_price_date: str
    last_completed_quarter_end: str
    backup_path: str | None
    output_path: str
    coverage_report_path: str | None


def expand_fundamentals(config: ExpandFundamentalsConfig) -> ExpandFundamentalsReport:
    data_dir = Path(config.data_dir)
    fundamentals_path = data_dir / "fundamentals.parquet"
    prices_path = data_dir / "prices.parquet"
    benchmark_path = data_dir / "benchmark.parquet"

    if not fundamentals_path.exists():
        raise RuntimeError(f"Missing fundamentals file: {fundamentals_path}")
    if not prices_path.exists():
        raise RuntimeError(f"Missing prices file: {prices_path}")
    if not benchmark_path.exists():
        raise RuntimeError(f"Missing benchmark file: {benchmark_path}")

    fundamentals = pd.read_parquet(fundamentals_path).copy()
    rows_before = len(fundamentals)
    fundamentals["report_date"] = pd.to_datetime(fundamentals["report_date"], errors="coerce")
    fundamentals["available_date"] = pd.to_datetime(fundamentals["available_date"], errors="coerce")
    fundamentals = fundamentals.dropna(subset=["symbol", "report_date"]).copy()

    required_columns = ["symbol", "report_date", "available_date", *REQUIRED_FUNDAMENTAL_FIELDS]
    for col in required_columns:
        if col not in fundamentals.columns:
            fundamentals[col] = np.nan
    fundamentals = fundamentals[required_columns].copy()

    last_price_date = _read_last_date(prices_path, date_col="date")
    last_benchmark_date = _read_last_date(benchmark_path, date_col="date")
    last_date = max(last_price_date, last_benchmark_date)
    last_completed_quarter_end = _last_completed_quarter_end(last_date, config.fiscal_quarter_freq)
    quarter_ends = _quarter_end_grid(
        last_completed_quarter_end=last_completed_quarter_end,
        quarters=config.quarters,
        freq=config.fiscal_quarter_freq,
    )

    symbols = sorted(fundamentals["symbol"].astype(str).unique().tolist())
    panel = _build_panel_index(symbols, quarter_ends)
    expanded = panel.merge(
        fundamentals,
        on=["symbol", "report_date"],
        how="left",
    )

    expanded["available_date"] = expanded["available_date"].fillna(
        expanded["report_date"] + pd.Timedelta(days=int(config.fundamental_lag_days))
    )

    expanded = expanded.sort_values(["symbol", "report_date"]).reset_index(drop=True)
    expanded["shares_outstanding"] = (
        pd.to_numeric(expanded["shares_outstanding"], errors="coerce")
        .groupby(expanded["symbol"], observed=True)
        .ffill()
    )

    backup_path = None
    if config.backup:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        backup_path = fundamentals_path.with_suffix(f".parquet.bak.{stamp}")
        fundamentals_path.replace(backup_path)

    expanded.to_parquet(fundamentals_path, index=False)

    coverage_report_path = None
    if config.coverage_report:
        coverage_report_path = str(data_dir / "fundamentals_coverage_report.csv")
        _write_coverage_report(expanded, Path(coverage_report_path))

    _update_manifest(
        data_dir=data_dir,
        report_fields={
            "fundamentals_expanded_at_utc": datetime.now(timezone.utc).isoformat(),
            "fundamentals_quarters": int(config.quarters),
            "fundamentals_last_completed_quarter_end": str(last_completed_quarter_end.date()),
            "fundamentals_rows": int(len(expanded)),
        },
    )

    return ExpandFundamentalsReport(
        data_dir=str(data_dir),
        quarters=int(config.quarters),
        symbols=len(symbols),
        rows_before=int(rows_before),
        rows_after=int(len(expanded)),
        last_price_date=str(last_price_date.date()),
        last_completed_quarter_end=str(last_completed_quarter_end.date()),
        backup_path=str(backup_path) if backup_path else None,
        output_path=str(fundamentals_path),
        coverage_report_path=coverage_report_path,
    )


def _read_last_date(path: Path, date_col: str) -> pd.Timestamp:
    frame = pd.read_parquet(path, columns=[date_col])
    return pd.Timestamp(pd.to_datetime(frame[date_col], errors="coerce").max())


def _last_completed_quarter_end(last_date: pd.Timestamp, freq: str) -> pd.Timestamp:
    period = pd.Period(last_date, freq=freq)
    end = pd.Timestamp(period.end_time.date())
    if end > last_date.normalize():
        period = period - 1
        end = pd.Timestamp(period.end_time.date())
    return end


def _quarter_end_grid(
    last_completed_quarter_end: pd.Timestamp,
    quarters: int,
    freq: str,
) -> pd.DatetimeIndex:
    end_period = pd.Period(last_completed_quarter_end, freq=freq)
    periods = pd.period_range(end=end_period, periods=int(quarters), freq=freq)
    ends = [pd.Timestamp(period.end_time.date()) for period in periods]
    return pd.DatetimeIndex(ends, name="report_date")


def _build_panel_index(symbols: list[str], quarter_ends: pd.DatetimeIndex) -> pd.DataFrame:
    symbol_index = pd.Index(symbols, name="symbol")
    multi = pd.MultiIndex.from_product([symbol_index, quarter_ends], names=["symbol", "report_date"])
    return multi.to_frame(index=False)


def _write_coverage_report(expanded: pd.DataFrame, path: Path) -> None:
    rows = []
    for symbol, group in expanded.groupby("symbol", observed=True):
        row = {"symbol": symbol, "quarters": int(group["report_date"].nunique())}
        for field in REQUIRED_FUNDAMENTAL_FIELDS:
            row[f"{field}_non_null"] = int(pd.to_numeric(group[field], errors="coerce").notna().sum())
        rows.append(row)
    pd.DataFrame(rows).sort_values(["quarters", "symbol"]).to_csv(path, index=False)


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


def _build_arg_parser():
    import argparse

    parser = argparse.ArgumentParser(description="Expand fundamentals.parquet into a fixed quarterly panel.")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--quarters", type=int, default=50)
    parser.add_argument("--fiscal-quarter-freq", default="Q-MAR")
    parser.add_argument("--fundamental-lag-days", type=int, default=45)
    parser.add_argument("--no-backup", action="store_true")
    parser.add_argument("--no-coverage-report", action="store_true")
    return parser


def _main() -> None:
    args = _build_arg_parser().parse_args()
    report = expand_fundamentals(
        ExpandFundamentalsConfig(
            data_dir=Path(args.data_dir),
            quarters=args.quarters,
            fiscal_quarter_freq=args.fiscal_quarter_freq,
            fundamental_lag_days=args.fundamental_lag_days,
            backup=not args.no_backup,
            coverage_report=not args.no_coverage_report,
        )
    )
    print(f"Data dir: {report.data_dir}")
    print(f"Symbols: {report.symbols}")
    print(f"Rows before: {report.rows_before}")
    print(f"Rows after: {report.rows_after}")
    print(f"Last price date: {report.last_price_date}")
    print(f"Last completed quarter end: {report.last_completed_quarter_end}")
    if report.backup_path:
        print(f"Backup: {report.backup_path}")
    print(f"Output: {report.output_path}")
    if report.coverage_report_path:
        print(f"Coverage report: {report.coverage_report_path}")


if __name__ == "__main__":
    _main()
