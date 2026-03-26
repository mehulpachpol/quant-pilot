from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


DEFAULT_NULL_ALL_COLUMNS = [
    "revenue",
    "ebitda",
    "net_income",
    "eps",
    "available_date_nse",
    "revenue_nse",
    "net_income_nse",
    "eps_nse",
]


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Drop rows from quarterly_results_combined.parquet where all specified fields are null. "
            "Useful to remove completely empty quarter rows for symbols with no data that far back."
        )
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument(
        "--filename",
        default="quarterly_results_combined.parquet",
        help="Parquet file name inside --data-dir to clean in-place.",
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Write a timestamped .bak parquet alongside the input before overwriting.",
    )
    parser.add_argument(
        "--null-all-columns",
        nargs="+",
        default=DEFAULT_NULL_ALL_COLUMNS,
        help="Columns that must all be null for the row to be dropped.",
    )
    args = parser.parse_args()

    path = args.data_dir / args.filename
    if not path.exists():
        raise SystemExit(f"Missing input parquet: {path}")

    df = pd.read_parquet(path)
    before = len(df)

    cols = [c for c in args.null_all_columns if c in df.columns]
    if not cols:
        raise SystemExit(
            f"None of the specified columns exist in the file. Available columns: {sorted(df.columns)}"
        )

    # Treat missing columns as null by requiring only existing columns to be null.
    drop_mask = df[cols].isna().all(axis=1)
    dropped = int(drop_mask.sum())
    kept = int((~drop_mask).sum())
    out = df.loc[~drop_mask].copy()

    if args.backup:
        backup = path.with_suffix(f".parquet.bak.{_stamp()}")
        path.replace(backup)
        out.to_parquet(path, index=False)
        print(f"Backup: {backup}")
        print(f"Wrote:  {path}")
    else:
        out.to_parquet(path, index=False)
        print(f"Wrote: {path}")

    print(f"Rows before: {before}")
    print(f"Rows dropped: {dropped}")
    print(f"Rows after:  {kept}")
    print(f"Null-all columns used: {cols}")


if __name__ == "__main__":
    main()

