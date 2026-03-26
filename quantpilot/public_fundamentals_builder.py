from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Any

import numpy as np
import pandas as pd

from quantpilot.nse_public_filings import (
    NseFilingsConfig,
    build_nse_session,
    fetch_financial_results_index,
    parse_annual_facts_from_item,
    parse_quarterly_facts_from_item,
)

_THREAD_LOCAL = threading.local()


def _get_thread_session():
    # requests.Session is not thread-safe; keep one session per worker thread.
    session = getattr(_THREAD_LOCAL, "session", None)
    if session is None:
        session = build_nse_session()
        _THREAD_LOCAL.session = session
    return session


@dataclass(slots=True)
class PublicFundamentalsBuildConfig:
    data_dir: Path = Path("data")
    quarters: int = 50
    annual_years: int = 15
    index: str = "equities"
    consolidated_preference: tuple[str, ...] = ("Consolidated", "Non-Consolidated")
    max_symbols: int | None = None
    max_workers: int = 8
    pause_seconds: float = 0.05
    timeout_seconds: float = 20.0


@dataclass(slots=True)
class PublicFundamentalsBuildReport:
    symbols: int
    quarterly_rows: int
    annual_rows: int
    fundamentals_rows_before: int
    fundamentals_rows_after: int
    output_dir: str


def build_public_fundamentals(config: PublicFundamentalsBuildConfig) -> PublicFundamentalsBuildReport:
    data_dir = Path(config.data_dir)
    universe = pd.read_parquet(data_dir / "universe.parquet").sort_values("symbol").reset_index(drop=True)
    symbols = universe["symbol"].astype(str).unique().tolist()
    if config.max_symbols is not None:
        symbols = symbols[: int(config.max_symbols)]

    fundamentals_path = data_dir / "fundamentals.parquet"
    fundamentals = pd.read_parquet(fundamentals_path).copy()
    fundamentals_rows_before = len(fundamentals)
    fundamentals["report_date"] = pd.to_datetime(fundamentals["report_date"], errors="coerce")
    fundamentals["available_date"] = pd.to_datetime(fundamentals["available_date"], errors="coerce")

    filings_cfg = NseFilingsConfig(
        pause_seconds=config.pause_seconds,
        timeout_seconds=config.timeout_seconds,
    )

    quarterly = _download_quarterly_panel(
        symbols=symbols,
        index=config.index,
        quarters=config.quarters,
        consolidated_preference=config.consolidated_preference,
        filings_cfg=filings_cfg,
        max_workers=config.max_workers,
    )
    annual = _download_annual_panel(
        symbols=symbols,
        index=config.index,
        years=config.annual_years,
        consolidated_preference=config.consolidated_preference,
        filings_cfg=filings_cfg,
        max_workers=max(1, config.max_workers // 2),
    )

    quarterly_path = data_dir / "nse_quarterly_results.parquet"
    annual_path = data_dir / "nse_annual_financials.parquet"
    quarterly.to_parquet(quarterly_path, index=False)
    annual.to_parquet(annual_path, index=False)

    fundamentals = _merge_quarterly_into_fundamentals(fundamentals, quarterly)
    # Quarterly results cover revenue/net income/eps. Many balance-sheet + cashflow fields
    # are only reliably available annually via XBRL; merge them "as-of" into each quarterly row.
    fundamentals = _merge_annual_into_fundamentals(fundamentals, annual)
    fundamentals.to_parquet(fundamentals_path, index=False)

    manifest_path = data_dir / "dataset_manifest.json"
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}
    else:
        manifest = {}
    manifest.setdefault("updates", {})
    manifest["updates"].update(
        {
            "public_fundamentals_updated_at_utc": datetime.now(timezone.utc).isoformat(),
            "public_quarters": int(config.quarters),
            "public_annual_years": int(config.annual_years),
            "nse_quarterly_results_file": str(quarterly_path),
            "nse_annual_financials_file": str(annual_path),
        }
    )
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return PublicFundamentalsBuildReport(
        symbols=len(symbols),
        quarterly_rows=len(quarterly),
        annual_rows=len(annual),
        fundamentals_rows_before=fundamentals_rows_before,
        fundamentals_rows_after=len(fundamentals),
        output_dir=str(data_dir),
    )


def _download_quarterly_panel(
    *,
    symbols: list[str],
    index: str,
    quarters: int,
    consolidated_preference: tuple[str, ...],
    filings_cfg: NseFilingsConfig,
    max_workers: int,
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
        futures = {
            pool.submit(
                _fetch_quarterly_for_symbol,
                symbol,
                index,
                quarters,
                consolidated_preference,
                filings_cfg,
            ): symbol
            for symbol in symbols
        }
        for future in as_completed(futures):
            result = future.result()
            if result:
                rows.extend(result)
    frame = pd.DataFrame(rows)
    if frame.empty:
        return pd.DataFrame(
            columns=[
                "symbol",
                "report_date",
                "available_date",
                "consolidated",
                "audited",
                "indas",
                "revenue",
                "net_income",
                "eps_basic",
                "eps_diluted",
                "source_xbrl",
            ]
        )
    frame["report_date"] = pd.to_datetime(frame["report_date"], errors="coerce")
    frame["available_date"] = pd.to_datetime(frame["available_date"], errors="coerce")
    frame = frame.dropna(subset=["symbol", "report_date"]).sort_values(["symbol", "report_date"])
    return frame.reset_index(drop=True)


def _fetch_quarterly_for_symbol(
    symbol: str,
    index: str,
    quarters: int,
    consolidated_preference: tuple[str, ...],
    config: NseFilingsConfig,
) -> list[dict[str, Any]]:
    session = _get_thread_session()
    try:
        items = fetch_financial_results_index(
            session,
            symbol,
            period="Quarterly",
            index=index,
            config=config,
        )
    except Exception as exc:
        print(f"[public_fundamentals] {symbol}: quarterly index fetch failed: {exc}")
        return []
    if not items:
        print(f"[public_fundamentals] {symbol}: quarterly index empty")
        return []
    # Prefer non-cumulative if present.
    items = [it for it in items if str(it.get("cumulative", "")).lower().startswith("non")] or items
    # Pick desired consolidated flag order.
    ordered: list[dict[str, Any]] = []
    for pref in consolidated_preference:
        ordered.extend([it for it in items if str(it.get("consolidated", "")) == pref])
    ordered.extend([it for it in items if it not in ordered])
    # Keep the most recent N quarter ends.
    by_end: dict[pd.Timestamp, dict[str, Any]] = {}
    for it in ordered:
        end = pd.to_datetime(it.get("toDate"), errors="coerce")
        if pd.isna(end):
            continue
        ts = pd.Timestamp(end).normalize()
        by_end.setdefault(ts, it)
    selected = [by_end[key] for key in sorted(by_end.keys(), reverse=True)[: int(quarters)]]

    parsed: list[dict[str, Any]] = []
    for item in selected:
        try:
            row = parse_quarterly_facts_from_item(session, item, config=config)
        except Exception as exc:
            row = None
            print(
                f"[public_fundamentals] {symbol}: quarterly XBRL parse failed for toDate={item.get('toDate')}: {exc}"
            )
        if row is not None and row.get("symbol"):
            parsed.append(row)
    if parsed:
        newest = max(pd.to_datetime(r.get("report_date"), errors="coerce") for r in parsed)
        print(f"[public_fundamentals] {symbol}: quarterly ok rows={len(parsed)} newest={newest.date() if pd.notna(newest) else 'NA'}")
    else:
        print(f"[public_fundamentals] {symbol}: quarterly parsed 0 rows (no XBRL?)")
    return parsed


def _download_annual_panel(
    *,
    symbols: list[str],
    index: str,
    years: int,
    consolidated_preference: tuple[str, ...],
    filings_cfg: NseFilingsConfig,
    max_workers: int,
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
        futures = {
            pool.submit(
                _fetch_annual_for_symbol,
                symbol,
                index,
                years,
                consolidated_preference,
                filings_cfg,
            ): symbol
            for symbol in symbols
        }
        for future in as_completed(futures):
            result = future.result()
            if result:
                rows.extend(result)
    frame = pd.DataFrame(rows)
    if frame.empty:
        return pd.DataFrame(
            columns=[
                "symbol",
                "report_date",
                "available_date",
                "consolidated",
                "audited",
                "indas",
                "revenue",
                "net_income",
                "operating_cash_flow",
                "capex",
                "free_cash_flow",
                "total_assets",
                "equity",
                "total_debt",
                "cash",
                "shares_outstanding",
                "source_xbrl",
            ]
        )
    frame["report_date"] = pd.to_datetime(frame["report_date"], errors="coerce")
    frame["available_date"] = pd.to_datetime(frame["available_date"], errors="coerce")
    frame = frame.dropna(subset=["symbol", "report_date"]).sort_values(["symbol", "report_date"])
    return frame.reset_index(drop=True)


def _fetch_annual_for_symbol(
    symbol: str,
    index: str,
    years: int,
    consolidated_preference: tuple[str, ...],
    config: NseFilingsConfig,
) -> list[dict[str, Any]]:
    session = _get_thread_session()
    try:
        items = fetch_financial_results_index(
            session,
            symbol,
            period="Annual",
            index=index,
            config=config,
        )
    except Exception as exc:
        print(f"[public_fundamentals] {symbol}: annual index fetch failed: {exc}")
        return []
    if not items:
        print(f"[public_fundamentals] {symbol}: annual index empty")
        return []
    ordered: list[dict[str, Any]] = []
    for pref in consolidated_preference:
        ordered.extend([it for it in items if str(it.get("consolidated", "")) == pref])
    ordered.extend([it for it in items if it not in ordered])
    by_end: dict[pd.Timestamp, dict[str, Any]] = {}
    for it in ordered:
        end = pd.to_datetime(it.get("toDate"), errors="coerce")
        if pd.isna(end):
            continue
        ts = pd.Timestamp(end).normalize()
        by_end.setdefault(ts, it)
    selected = [by_end[key] for key in sorted(by_end.keys(), reverse=True)[: int(years)]]

    parsed: list[dict[str, Any]] = []
    for item in selected:
        try:
            row = parse_annual_facts_from_item(session, item, config=config)
        except Exception as exc:
            row = None
            print(
                f"[public_fundamentals] {symbol}: annual XBRL parse failed for toDate={item.get('toDate')}: {exc}"
            )
        if row is not None and row.get("symbol"):
            parsed.append(row)
    if parsed:
        newest = max(pd.to_datetime(r.get("report_date"), errors="coerce") for r in parsed)
        print(f"[public_fundamentals] {symbol}: annual ok rows={len(parsed)} newest={newest.date() if pd.notna(newest) else 'NA'}")
    else:
        print(f"[public_fundamentals] {symbol}: annual parsed 0 rows (no XBRL?)")
    return parsed


def _merge_quarterly_into_fundamentals(
    fundamentals: pd.DataFrame,
    quarterly: pd.DataFrame,
) -> pd.DataFrame:
    if quarterly.empty:
        return fundamentals
    frame = fundamentals.copy()
    frame["report_date"] = pd.to_datetime(frame["report_date"], errors="coerce")
    quarterly = quarterly.copy()
    quarterly["report_date"] = pd.to_datetime(quarterly["report_date"], errors="coerce")

    merge_cols = ["symbol", "report_date", "revenue", "net_income", "eps_basic"]
    quarterly_slim = quarterly[merge_cols].rename(columns={"eps_basic": "eps"})
    combined = frame.merge(
        quarterly_slim,
        on=["symbol", "report_date"],
        how="left",
        suffixes=("", "_nse"),
    )
    for col in ("revenue", "net_income", "eps"):
        if f"{col}_nse" in combined.columns:
            combined[col] = combined[f"{col}_nse"].combine_first(combined[col])
            combined = combined.drop(columns=[f"{col}_nse"])
    return combined


def _merge_annual_into_fundamentals(
    fundamentals: pd.DataFrame,
    annual: pd.DataFrame,
) -> pd.DataFrame:
    if annual.empty:
        return fundamentals
    frame = fundamentals.copy()
    frame["available_date"] = pd.to_datetime(frame["available_date"], errors="coerce")
    frame["report_date"] = pd.to_datetime(frame["report_date"], errors="coerce")

    annual_frame = annual.copy()
    annual_frame["available_date"] = pd.to_datetime(annual_frame["available_date"], errors="coerce")
    annual_frame["report_date"] = pd.to_datetime(annual_frame["report_date"], errors="coerce")
    annual_frame = annual_frame.dropna(subset=["symbol", "available_date"])

    annual_cols = [
        "operating_cash_flow",
        "capex",
        "free_cash_flow",
        "total_assets",
        "equity",
        "total_debt",
        "cash",
        "shares_outstanding",
    ]
    # Ensure columns exist in the fundamentals panel so downstream metric derivations don't break.
    for col in annual_cols:
        if col not in frame.columns:
            frame[col] = np.nan

    slim = annual_frame[["symbol", "available_date", *annual_cols]].copy()
    slim = (
        slim.sort_values(["symbol", "available_date"])
        .drop_duplicates(subset=["symbol", "available_date"], keep="last")
        .rename(columns={"available_date": "annual_available_date"})
        .reset_index(drop=True)
    )
    rename = {col: f"annual_{col}" for col in annual_cols}
    slim = slim.rename(columns=rename)

    out_frames: list[pd.DataFrame] = []
    frame = frame.sort_values(["symbol", "available_date"]).reset_index(drop=True)
    for symbol, left in frame.groupby("symbol", observed=True):
        right = slim.loc[slim["symbol"] == symbol].sort_values("annual_available_date")
        if right.empty:
            out_frames.append(left)
            continue
        merged = pd.merge_asof(
            left.sort_values("available_date"),
            right.drop(columns=["symbol"]),
            left_on="available_date",
            right_on="annual_available_date",
            direction="backward",
            allow_exact_matches=True,
        )
        for col in annual_cols:
            annual_col = f"annual_{col}"
            if annual_col in merged.columns:
                mask = merged[col].isna() & merged[annual_col].notna()
                if mask.any():
                    merged.loc[mask, col] = merged.loc[mask, annual_col]
            merged = merged.drop(columns=[f"annual_{col}"])
        merged = merged.drop(columns=["annual_available_date"])
        out_frames.append(merged)
    return pd.concat(out_frames, ignore_index=True).sort_values(["symbol", "available_date"]).reset_index(
        drop=True
    )
