from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

import pandas as pd


@dataclass(slots=True)
class CombinedQuarterlyResultsConfig:
    data_dir: Path = Path("data")
    quarters: int = 50
    output_filename: str = "quarterly_results_combined.parquet"
    universe_filename: str = "universe.parquet"
    fundamentals_filename: str = "fundamentals.parquet"
    nse_quarterly_filename: str = "nse_quarterly_results.parquet"
    manifest_filename: str = "dataset_manifest.json"


def build_combined_quarterly_results(
    config: CombinedQuarterlyResultsConfig,
) -> Path:
    data_dir = Path(config.data_dir)

    universe = pd.read_parquet(data_dir / config.universe_filename)
    symbols = universe["symbol"].astype(str).unique().tolist()

    fundamentals_path = data_dir / config.fundamentals_filename
    if not fundamentals_path.exists():
        raise FileNotFoundError(f"Missing fundamentals file: {fundamentals_path}")
    fundamentals = pd.read_parquet(fundamentals_path).copy()

    fundamentals["symbol"] = fundamentals["symbol"].astype(str)
    fundamentals["report_date"] = pd.to_datetime(fundamentals["report_date"], errors="coerce")
    fundamentals["available_date"] = pd.to_datetime(fundamentals["available_date"], errors="coerce")
    fundamentals = fundamentals.dropna(subset=["symbol", "report_date"])

    # Determine last completed quarter end.
    last_q = fundamentals["report_date"].max()
    manifest_path = data_dir / config.manifest_filename
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            last_completed = (
                manifest.get("updates", {}) or {}
            ).get("fundamentals_last_completed_quarter_end")
            if last_completed:
                parsed = pd.to_datetime(last_completed, errors="coerce")
                if parsed is not pd.NaT and not pd.isna(parsed):
                    last_q = pd.Timestamp(parsed)
        except Exception:
            pass
    if pd.isna(last_q):
        raise ValueError("Could not infer last completed quarter end from fundamentals/manifest.")
    last_q = pd.Timestamp(last_q).normalize()

    quarter_ends = pd.date_range(end=last_q, periods=int(config.quarters), freq="QE-DEC")

    base = pd.DataFrame(
        {
            "symbol": pd.Index(symbols, dtype="object").repeat(len(quarter_ends)),
            "report_date": list(quarter_ends) * len(symbols),
        }
    )

    # Map fundamentals -> quarter rows (Yahoo and already-merged values).
    fcols = [
        "symbol",
        "report_date",
        "available_date",
        "revenue",
        "ebitda",
        "net_income",
        "eps",
    ]
    for col in fcols:
        if col not in fundamentals.columns:
            fundamentals[col] = pd.NA
    fslim = fundamentals[fcols].copy()
    fslim = (
        fslim.sort_values(["symbol", "report_date", "available_date"])
        .drop_duplicates(subset=["symbol", "report_date"], keep="last")
        .reset_index(drop=True)
    )
    merged = base.merge(fslim, on=["symbol", "report_date"], how="left")

    # Merge NSE quarterly (if present) and fill values preferentially (NSE when present).
    nse_path = data_dir / config.nse_quarterly_filename
    if nse_path.exists():
        nse = pd.read_parquet(nse_path).copy()
        if not nse.empty:
            nse["symbol"] = nse["symbol"].astype(str)
            nse["report_date"] = pd.to_datetime(nse["report_date"], errors="coerce")
            nse["available_date"] = pd.to_datetime(nse["available_date"], errors="coerce")
            nse = nse.dropna(subset=["symbol", "report_date"])
            nse = nse.rename(
                columns={
                    "available_date": "available_date_nse",
                    "revenue": "revenue_nse",
                    "net_income": "net_income_nse",
                    "eps_basic": "eps_nse",
                }
            )
            nse_cols = [
                "symbol",
                "report_date",
                "available_date_nse",
                "revenue_nse",
                "net_income_nse",
                "eps_nse",
            ]
            for c in nse_cols:
                if c not in nse.columns:
                    nse[c] = pd.NA
            nse_slim = (
                nse[nse_cols]
                .sort_values(["symbol", "report_date", "available_date_nse"])
                .drop_duplicates(subset=["symbol", "report_date"], keep="last")
                .reset_index(drop=True)
            )
            merged = merged.merge(nse_slim, on=["symbol", "report_date"], how="left")

            # Fill the combined values field-by-field using NSE when present.
            for combined_col, nse_col in [
                ("revenue", "revenue_nse"),
                ("net_income", "net_income_nse"),
                ("eps", "eps_nse"),
            ]:
                if combined_col not in merged.columns:
                    merged[combined_col] = pd.NA
                merged[combined_col] = merged[nse_col].combine_first(merged[combined_col])

            # If the row's available_date is missing, prefer NSE filing date.
            if "available_date" in merged.columns:
                merged["available_date"] = merged["available_date"].combine_first(
                    merged["available_date_nse"]
                )
            else:
                merged["available_date"] = merged["available_date_nse"]

            # Add simple provenance flags.
            for metric, nse_col in [
                ("revenue", "revenue_nse"),
                ("net_income", "net_income_nse"),
                ("eps", "eps_nse"),
            ]:
                src = pd.Series("missing", index=merged.index, dtype="object")
                src = src.mask(merged[metric].notna(), "yahoo_or_existing")
                src = src.mask(merged[nse_col].notna(), "nse")
                merged[f"{metric}_source"] = src

    merged = merged.sort_values(["symbol", "report_date"]).reset_index(drop=True)

    out_path = data_dir / config.output_filename
    merged.to_parquet(out_path, index=False)

    # Update manifest.
    manifest_path = data_dir / config.manifest_filename
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}
    else:
        manifest = {}
    manifest.setdefault("updates", {})
    manifest["updates"]["quarterly_results_combined_file"] = str(out_path)
    manifest["updates"]["quarterly_results_combined_quarters"] = int(config.quarters)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return out_path
