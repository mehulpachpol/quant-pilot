from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from io import StringIO
import json
from pathlib import Path
import time
from typing import Any

import numpy as np
import pandas as pd
import requests


NSE_EQUITY_LIST_SOURCE = {
    "name": "nse_equity_list",
    "csv_url": "https://archives.nseindia.com/content/equities/EQUITY_L.csv",
}

NSE_UNIVERSE_SOURCES = (
    {
        "name": "nifty500",
        "page_url": "https://www.niftyindices.com/indices/equity/broad-based-indices/nifty-500",
        "csv_url": "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv",
    },
    {
        "name": "niftysmallcap250",
        "page_url": "https://www.niftyindices.com/indices/equity/broad-based-indices/niftysmallcap250",
        "csv_url": "https://www.niftyindices.com/IndexConstituent/ind_niftysmallcap250list.csv",
    },
)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/133.0.0.0 Safari/537.36"
    ),
    "Accept": "text/csv,application/json,text/plain,text/html,*/*",
    "Accept-Language": "en-US,en;q=0.9",
}

INCOME_STATEMENT_ALIASES = {
    "revenue": ("Total Revenue", "Operating Revenue", "Revenue"),
    "ebitda": ("EBITDA", "Normalized EBITDA"),
    "net_income": (
        "Net Income",
        "Net Income Common Stockholders",
        "Net Income Including Noncontrolling Interests",
    ),
    "eps": ("Diluted EPS", "Basic EPS", "Reported EPS"),
    "ebit": ("EBIT", "Normalized EBIT"),
}

BALANCE_SHEET_ALIASES = {
    "total_debt": ("Total Debt",),
    "equity": (
        "Stockholders Equity",
        "Common Stock Equity",
        "Total Equity Gross Minority Interest",
    ),
    "total_assets": ("Total Assets",),
    "shares_outstanding": ("Ordinary Shares Number", "Share Issued"),
    "cash": (
        "Cash Cash Equivalents And Short Term Investments",
        "Cash And Cash Equivalents",
        "Cash Equivalents",
    ),
}

CASHFLOW_ALIASES = {
    "free_cash_flow": ("Free Cash Flow",),
    "capex": ("Capital Expenditure",),
    "operating_cash_flow": (
        "Operating Cash Flow",
        "Cash Flow From Continuing Operating Activities",
    ),
}

DEBT_COMPONENT_ALIASES = (
    "Current Debt And Capital Lease Obligation",
    "Current Debt",
    "Long Term Debt And Capital Lease Obligation",
    "Long Term Debt",
)


@dataclass(slots=True)
class DatasetBuildConfig:
    output_dir: Path = Path("data")
    start_date: str = "2012-01-01"
    end_date: str | None = None
    benchmark_symbol: str = "^NSEI"
    universe_source: str = "indices"  # "indices" | "nse_equity_list"
    target_universe_size: int | None = None
    min_market_cap_inr: float = 10_000_000_000.0  # 1000 Cr INR
    min_adv_inr: float = 50_000_000.0  # 5 Cr INR
    adv_lookback_days: int = 63
    prefilter_lookback_days: int = 120
    price_batch_size: int = 40
    max_symbols: int | None = None
    pause_seconds: float = 0.2
    timeout_seconds: float = 30.0
    max_workers: int = 4
    fundamental_lag_days: int = 45


@dataclass(slots=True)
class DatasetBuildReport:
    universe_size: int
    price_rows: int
    fundamental_rows: int
    benchmark_rows: int
    failure_rows: int
    output_dir: str


@dataclass(slots=True)
class SymbolFetchResult:
    symbol: str
    yahoo_symbol: str
    fundamentals: pd.DataFrame
    shares: pd.DataFrame
    failures: list[dict[str, str]]
    used_share_fallback: bool


def build_dataset(config: DatasetBuildConfig) -> DatasetBuildReport:
    yf = _import_yfinance()
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)

    universe = _fetch_universe(session, config)
    if config.universe_source == "nse_equity_list" and config.target_universe_size:
        universe = _prefilter_universe(yf, universe, config)
    prices = _download_prices(yf, universe, config)
    benchmark = _download_benchmark(yf, config)
    fundamentals, shares, failures = _download_fundamentals_and_shares(yf, universe, config)
    prices = _attach_market_cap(prices, shares)

    prices.to_parquet(output_dir / "prices.parquet", index=False)
    fundamentals.to_parquet(output_dir / "fundamentals.parquet", index=False)
    benchmark.to_parquet(output_dir / "benchmark.parquet", index=False)
    universe.to_parquet(output_dir / "universe.parquet", index=False)
    if failures:
        pd.DataFrame(failures).to_csv(output_dir / "dataset_builder_failures.csv", index=False)

    summary = DatasetBuildReport(
        universe_size=int(universe["symbol"].nunique()),
        price_rows=len(prices),
        fundamental_rows=len(fundamentals),
        benchmark_rows=len(benchmark),
        failure_rows=len(failures),
        output_dir=str(output_dir),
    )
    manifest = {
        "summary": asdict(summary),
        "sources": {
            "nse_universe": _describe_universe_sources(config),
            "yahoo_finance": {
                "benchmark_symbol": config.benchmark_symbol,
                "available_date_note": (
                    "Quarterly fundamentals use an approximate available_date of "
                    f"report_date + {config.fundamental_lag_days} days because Yahoo "
                    "statement tables do not provide a reliable historical filing date."
                ),
            },
        },
        "universe_filters": {
            "universe_source": config.universe_source,
            "target_universe_size": config.target_universe_size,
            "min_market_cap_inr": config.min_market_cap_inr,
            "min_adv_inr": config.min_adv_inr,
            "adv_lookback_days": config.adv_lookback_days,
            "prefilter_lookback_days": config.prefilter_lookback_days,
        },
    }
    with (output_dir / "dataset_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    return summary


def _import_yfinance():
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError(
            "yfinance is required for dataset building. Install project dependencies first."
        ) from exc
    return yf


def _fetch_universe(session: requests.Session, config: DatasetBuildConfig) -> pd.DataFrame:
    if config.universe_source == "indices":
        frames = [_fetch_nse_constituents(session, source, config.timeout_seconds) for source in NSE_UNIVERSE_SOURCES]
        universe = pd.concat(frames, ignore_index=True)
    elif config.universe_source == "nse_equity_list":
        universe = _fetch_nse_equity_list(session, config.timeout_seconds)
    else:
        raise ValueError(
            f"Unsupported universe_source={config.universe_source!r}. "
            "Use 'indices' or 'nse_equity_list'."
        )
    universe["symbol"] = universe["symbol"].astype(str).str.strip().str.upper()
    universe = universe.loc[universe["symbol"].ne("")]
    universe["yahoo_symbol"] = universe["symbol"].map(_make_yahoo_symbol)
    universe = (
        universe.groupby("symbol", as_index=False)
        .agg(
            company_name=("company_name", _first_non_empty),
            series=("series", _first_non_empty),
            isin=("isin", _first_non_empty),
            source_index=("source_index", lambda s: "|".join(sorted(set(s)))),
            yahoo_symbol=("yahoo_symbol", "first"),
        )
        .sort_values("symbol")
        .reset_index(drop=True)
    )
    if config.max_symbols is not None:
        universe = universe.head(config.max_symbols).copy()
    return universe


def _fetch_nse_equity_list(session: requests.Session, timeout_seconds: float) -> pd.DataFrame:
    url = NSE_EQUITY_LIST_SOURCE["csv_url"]
    errors: list[str] = []
    for attempt in range(1, 4):
        try:
            response = session.get(url, timeout=timeout_seconds)
            response.raise_for_status()
            frame = pd.read_csv(StringIO(response.text))
            cols = {_normalize_label(c): c for c in frame.columns}
            sym_col = _resolve_column(cols, ("symbol",))
            name_col = _resolve_column(cols, ("nameofcompany", "companyname", "name"))
            series_col = _resolve_column(cols, ("series",))
            isin_col = _resolve_column(cols, ("isinnumber", "isin"))
            if sym_col is None:
                raise ValueError("EQUITY_L.csv missing SYMBOL column")
            normalized = pd.DataFrame(
                {
                    "symbol": frame[sym_col].astype(str).str.strip(),
                    "company_name": frame[name_col].astype(str).str.strip()
                    if name_col
                    else frame[sym_col].astype(str).str.strip(),
                    "series": frame[series_col].astype(str).str.strip() if series_col else "EQ",
                    "isin": frame[isin_col].astype(str).str.strip() if isin_col else "",
                    "source_index": NSE_EQUITY_LIST_SOURCE["name"],
                }
            )
            normalized["series"] = normalized["series"].astype(str).str.strip()
            normalized = normalized.loc[normalized["series"].eq("EQ")].copy()
            normalized = normalized.loc[normalized["symbol"].astype(str).str.strip().ne("")]
            return normalized.reset_index(drop=True)
        except Exception as exc:
            errors.append(str(exc))
            time.sleep(attempt)
    raise RuntimeError(f"Failed to fetch NSE equity list: {' | '.join(errors)}")


def _describe_universe_sources(config: DatasetBuildConfig) -> list[dict[str, str]]:
    if config.universe_source == "indices":
        return [
            {"name": source["name"], "page_url": source["page_url"], "csv_url": source["csv_url"]}
            for source in NSE_UNIVERSE_SOURCES
        ]
    if config.universe_source == "nse_equity_list":
        return [{"name": NSE_EQUITY_LIST_SOURCE["name"], "csv_url": NSE_EQUITY_LIST_SOURCE["csv_url"]}]
    return []


def _prefilter_universe(yf, universe: pd.DataFrame, config: DatasetBuildConfig) -> pd.DataFrame:
    # Download a recent window of prices to compute ADV and prune unmapped/untradeable symbols
    # before downloading full history.
    end = pd.Timestamp(config.end_date) if config.end_date else pd.Timestamp.utcnow().normalize()
    start = (end - pd.Timedelta(days=int(config.prefilter_lookback_days))).date().isoformat()
    temp_cfg = DatasetBuildConfig(
        output_dir=config.output_dir,
        start_date=start,
        end_date=end.date().isoformat(),
        benchmark_symbol=config.benchmark_symbol,
        universe_source=config.universe_source,
        target_universe_size=None,
        min_market_cap_inr=config.min_market_cap_inr,
        min_adv_inr=config.min_adv_inr,
        adv_lookback_days=config.adv_lookback_days,
        prefilter_lookback_days=config.prefilter_lookback_days,
        price_batch_size=config.price_batch_size,
        max_symbols=config.max_symbols,
        pause_seconds=config.pause_seconds,
        timeout_seconds=config.timeout_seconds,
        max_workers=config.max_workers,
        fundamental_lag_days=config.fundamental_lag_days,
    )
    recent_prices = _download_prices(yf, universe, temp_cfg)
    if recent_prices.empty:
        raise RuntimeError("Prefilter price download returned no rows.")
    recent_prices = recent_prices.sort_values(["symbol", "date"]).reset_index(drop=True)
    recent_prices["traded_value"] = recent_prices["close"].astype(float) * recent_prices["volume"].astype(float)

    def _adv_tail(group: pd.DataFrame) -> float:
        tail = group.tail(int(config.adv_lookback_days))
        if len(tail) < max(21, int(config.adv_lookback_days // 3)):
            return float("nan")
        return float(tail["traded_value"].mean())

    adv = recent_prices.groupby("symbol", observed=True).apply(_adv_tail).rename("adv_lookback").reset_index()
    adv = adv.dropna(subset=["adv_lookback"])
    adv = adv.loc[adv["adv_lookback"].ge(float(config.min_adv_inr))]
    if adv.empty:
        raise RuntimeError("No symbols passed the ADV filter in the prefilter stage.")

    keep_symbols = set(adv["symbol"].astype(str))
    candidate = universe.loc[universe["symbol"].astype(str).isin(keep_symbols)].copy()
    candidate = candidate.merge(adv, on="symbol", how="left")

    # Market cap from Yahoo fast_info (fallback to get_info).
    yahoo_lookup = dict(zip(candidate["symbol"], candidate["yahoo_symbol"], strict=False))

    def _fetch_mc(item: tuple[str, str]) -> tuple[str, float | None]:
        sym, ysym = item
        try:
            t = yf.Ticker(ysym)
            fi = getattr(t, "fast_info", None)
            mc = None
            if fi is not None:
                try:
                    mc = fi.get("marketCap") or fi.get("market_cap")
                except Exception:
                    try:
                        mc = fi["marketCap"]
                    except Exception:
                        mc = None
            if mc is None:
                info = t.get_info()
                mc = info.get("marketCap") if isinstance(info, dict) else None
            if mc is None:
                return sym, None
            return sym, float(mc)
        except Exception:
            return sym, None

    mc_rows: list[tuple[str, float | None]] = []
    # Be conservative: market cap calls can trigger Yahoo throttling quickly.
    with ThreadPoolExecutor(max_workers=min(8, max(4, int(config.max_workers)))) as pool:
        futures = {pool.submit(_fetch_mc, (sym, ysym)): sym for sym, ysym in yahoo_lookup.items()}
        for fut in as_completed(futures):
            mc_rows.append(fut.result())
    mc = pd.DataFrame(mc_rows, columns=["symbol", "market_cap_latest"])
    candidate = candidate.merge(mc, on="symbol", how="left")
    candidate["market_cap_ok"] = candidate["market_cap_latest"].ge(float(config.min_market_cap_inr))

    target = int(config.target_universe_size)

    primary = candidate.loc[candidate["market_cap_ok"].fillna(False)].copy()
    primary = primary.sort_values(["adv_lookback", "market_cap_latest"], ascending=[False, False])
    if len(primary) >= target:
        selected = primary.head(target).copy()
        selected["prefilter_pass_reason"] = "adv_and_market_cap"
        return selected.reset_index(drop=True)

    # If market cap is missing for some symbols, include them next (they still passed liquidity).
    missing_mc = candidate.loc[candidate["market_cap_latest"].isna()].copy()
    missing_mc = missing_mc.sort_values(["adv_lookback"], ascending=[False])
    needed = target - len(primary)
    secondary = missing_mc.head(max(0, needed)).copy()
    secondary["prefilter_pass_reason"] = "adv_only_market_cap_unknown"

    selected = pd.concat([primary.assign(prefilter_pass_reason="adv_and_market_cap"), secondary], ignore_index=True)
    if len(selected) >= target:
        return selected.head(target).reset_index(drop=True)

    # Last resort: if still short, include the next-most-liquid symbols even if market cap < threshold.
    remaining = candidate.loc[~candidate["symbol"].isin(set(selected["symbol"].astype(str)))].copy()
    remaining = remaining.sort_values(["adv_lookback", "market_cap_latest"], ascending=[False, False])
    tertiary = remaining.head(max(0, target - len(selected))).copy()
    tertiary["prefilter_pass_reason"] = "adv_only_market_cap_below_threshold"
    selected = pd.concat([selected, tertiary], ignore_index=True)
    return selected.head(target).reset_index(drop=True)

def _fetch_nse_constituents(
    session: requests.Session,
    source: dict[str, str],
    timeout_seconds: float,
) -> pd.DataFrame:
    errors: list[str] = []
    for attempt in range(1, 4):
        try:
            session.get(source["page_url"], timeout=timeout_seconds)
            response = session.get(
                source["csv_url"],
                headers={"Referer": source["page_url"]},
                timeout=timeout_seconds,
            )
            response.raise_for_status()
            if "sitefinity/status" in response.url or "Temporarily unavailable" in response.text:
                raise ValueError("NSE constituent CSV is temporarily unavailable")
            frame = pd.read_csv(StringIO(response.text))
            normalized = _normalize_universe_frame(frame, source["name"])
            if normalized.empty:
                raise ValueError("NSE constituent CSV returned no symbols")
            return normalized
        except Exception as exc:
            errors.append(str(exc))
            time.sleep(attempt)
    raise RuntimeError(
        f"Failed to fetch NSE constituents for {source['name']}: {' | '.join(errors)}"
    )


def _normalize_universe_frame(frame: pd.DataFrame, source_name: str) -> pd.DataFrame:
    columns = {_normalize_label(column): column for column in frame.columns}
    symbol_column = _resolve_column(columns, ("symbol", "ticker"))
    company_column = _resolve_column(columns, ("companyname", "company", "name"))
    series_column = _resolve_column(columns, ("series",))
    isin_column = _resolve_column(columns, ("isinnumber", "isin"))
    if symbol_column is None:
        raise ValueError(f"Unable to locate a symbol column in NSE universe payload for {source_name}.")
    normalized = pd.DataFrame(
        {
            "symbol": frame[symbol_column].astype(str).str.strip(),
            "company_name": frame[company_column].astype(str).str.strip()
            if company_column
            else frame[symbol_column].astype(str).str.strip(),
            "series": frame[series_column].astype(str).str.strip() if series_column else "EQ",
            "isin": frame[isin_column].astype(str).str.strip() if isin_column else "",
            "source_index": source_name,
        }
    )
    return normalized


def _download_prices(yf, universe: pd.DataFrame, config: DatasetBuildConfig) -> pd.DataFrame:
    symbol_lookup = dict(zip(universe["yahoo_symbol"], universe["symbol"], strict=False))
    frames: list[pd.DataFrame] = []
    yahoo_symbols = universe["yahoo_symbol"].tolist()
    end_value = _inclusive_end_date(config.end_date)
    # Yahoo rate limiting becomes frequent with large universes; prefer fewer threads.
    use_threads = len(yahoo_symbols) < 600
    for batch in _batched(yahoo_symbols, config.price_batch_size):
        downloaded = None
        for attempt in range(1, 5):
            try:
                downloaded = yf.download(
                    batch,
                    start=config.start_date,
                    end=end_value,
                    interval="1d",
                    auto_adjust=False,
                    actions=False,
                    progress=False,
                    group_by="ticker",
                    threads=use_threads,
                    multi_level_index=True,
                )
                break
            except Exception:
                # Back off on throttling and transient errors.
                time.sleep(max(float(config.pause_seconds), 1.0) * attempt * attempt)
        if downloaded is None:
            continue
        frame = _normalize_price_download(downloaded, batch, symbol_lookup)
        if not frame.empty:
            frames.append(frame)
        time.sleep(config.pause_seconds)
    if not frames:
        raise RuntimeError("Yahoo Finance price download returned no rows.")
    prices = pd.concat(frames, ignore_index=True).sort_values(["symbol", "date"])
    return prices.reset_index(drop=True)


def _normalize_price_download(
    downloaded: pd.DataFrame,
    batch: list[str],
    symbol_lookup: dict[str, str],
) -> pd.DataFrame:
    if downloaded is None or downloaded.empty:
        return pd.DataFrame(columns=["date", "symbol", "close", "volume"])

    frames: list[pd.DataFrame] = []
    multi_index = isinstance(downloaded.columns, pd.MultiIndex)
    for yahoo_symbol in batch:
        if multi_index:
            ticker_frame = _select_ticker_frame(downloaded, yahoo_symbol)
            if ticker_frame is None:
                continue
        else:
            if len(batch) != 1:
                continue
            ticker_frame = downloaded.copy()
        if ticker_frame.empty or "Close" not in ticker_frame.columns:
            continue
        ticker_frame = ticker_frame.reset_index()
        date_column = ticker_frame.columns[0]
        ticker_frame["date"] = _to_naive_datetime(ticker_frame[date_column])
        ticker_frame["symbol"] = symbol_lookup[yahoo_symbol]
        ticker_frame = ticker_frame.rename(columns={"Close": "close", "Volume": "volume"})
        frames.append(ticker_frame[["date", "symbol", "close", "volume"]])
    if not frames:
        return pd.DataFrame(columns=["date", "symbol", "close", "volume"])
    frame = pd.concat(frames, ignore_index=True)
    frame["close"] = pd.to_numeric(frame["close"], errors="coerce")
    frame["volume"] = pd.to_numeric(frame["volume"], errors="coerce").fillna(0.0)
    return frame.dropna(subset=["date", "close"])


def _download_benchmark(yf, config: DatasetBuildConfig) -> pd.DataFrame:
    end_value = _inclusive_end_date(config.end_date)
    downloaded = yf.download(
        config.benchmark_symbol,
        start=config.start_date,
        end=end_value,
        interval="1d",
        auto_adjust=False,
        actions=False,
        progress=False,
        group_by="ticker",
        threads=False,
        multi_level_index=True,
    )
    frame = _normalize_benchmark_download(downloaded)
    if frame.empty:
        raise RuntimeError(
            f"Yahoo Finance benchmark download returned no rows for {config.benchmark_symbol}."
        )
    return frame


def _normalize_benchmark_download(downloaded: pd.DataFrame) -> pd.DataFrame:
    if downloaded is None or downloaded.empty:
        return pd.DataFrame(columns=["date", "close"])
    if isinstance(downloaded.columns, pd.MultiIndex):
        ticker_candidates = list(dict.fromkeys(str(column[0]) for column in downloaded.columns))
        frame = None
        for ticker in ticker_candidates:
            frame = _select_ticker_frame(downloaded, ticker)
            if frame is not None and "Close" in frame.columns:
                break
        if frame is None:
            return pd.DataFrame(columns=["date", "close"])
    else:
        frame = downloaded.copy()
    frame = frame.reset_index()
    date_column = frame.columns[0]
    frame["date"] = _to_naive_datetime(frame[date_column])
    frame = frame.rename(columns={"Close": "close"})
    return frame[["date", "close"]].dropna()


def _select_ticker_frame(downloaded: pd.DataFrame, yahoo_symbol: str) -> pd.DataFrame | None:
    if not isinstance(downloaded.columns, pd.MultiIndex):
        return downloaded
    level_zero = set(downloaded.columns.get_level_values(0))
    level_one = set(downloaded.columns.get_level_values(1))
    if yahoo_symbol in level_zero:
        return downloaded[yahoo_symbol].copy()
    if yahoo_symbol in level_one:
        return downloaded.xs(yahoo_symbol, axis=1, level=1).copy()
    return None


def _download_fundamentals_and_shares(
    yf,
    universe: pd.DataFrame,
    config: DatasetBuildConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, list[dict[str, str]]]:
    results: list[SymbolFetchResult] = []
    failures: list[dict[str, str]] = []
    records = universe.to_dict("records")
    with ThreadPoolExecutor(max_workers=max(1, config.max_workers)) as executor:
        future_map = {
            executor.submit(_fetch_symbol_data, yf, record, config): record["symbol"]
            for record in records
        }
        for future in as_completed(future_map):
            symbol = future_map[future]
            try:
                result = future.result()
                results.append(result)
                failures.extend(result.failures)
            except Exception as exc:
                failures.append(
                    {
                        "symbol": symbol,
                        "stage": "symbol_fetch",
                        "message": str(exc),
                    }
                )

    fundamentals_frames = [result.fundamentals for result in results if not result.fundamentals.empty]
    shares_frames = [result.shares for result in results if not result.shares.empty]
    fundamentals = (
        pd.concat(fundamentals_frames, ignore_index=True).sort_values(["symbol", "report_date"])
        if fundamentals_frames
        else pd.DataFrame(
            columns=[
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
                "cash",
                "ebit",
            ]
        )
    )
    shares = (
        pd.concat(shares_frames, ignore_index=True).sort_values(["symbol", "date"])
        if shares_frames
        else pd.DataFrame(columns=["symbol", "date", "shares_outstanding"])
    )
    return fundamentals, shares, failures


def _fetch_symbol_data(yf, record: dict[str, Any], config: DatasetBuildConfig) -> SymbolFetchResult:
    symbol = str(record["symbol"])
    yahoo_symbol = str(record["yahoo_symbol"])
    ticker = yf.Ticker(yahoo_symbol)
    failures: list[dict[str, str]] = []

    income_stmt = _safe_fetch_statement(
        ticker.get_income_stmt,
        symbol,
        "income_stmt",
        failures,
        freq="quarterly",
    )
    balance_sheet = _safe_fetch_statement(
        ticker.get_balance_sheet,
        symbol,
        "balance_sheet",
        failures,
        freq="quarterly",
    )
    cashflow = _safe_fetch_statement(
        ticker.get_cashflow,
        symbol,
        "cashflow",
        failures,
        freq="quarterly",
    )
    shares = _safe_fetch_shares(ticker, symbol, config, failures)

    share_fallback = None
    used_share_fallback = False
    if shares.empty:
        share_fallback = _safe_fetch_share_fallback(ticker, symbol, failures)
        used_share_fallback = share_fallback is not None
        if share_fallback is not None:
            shares = pd.DataFrame(
                {
                    "symbol": [symbol],
                    "date": [pd.Timestamp(config.start_date)],
                    "shares_outstanding": [share_fallback],
                }
            )

    fundamentals = _build_fundamentals_frame(
        symbol=symbol,
        income_stmt=income_stmt,
        balance_sheet=balance_sheet,
        cashflow=cashflow,
        shares_history=shares,
        lag_days=config.fundamental_lag_days,
    )
    time.sleep(config.pause_seconds)
    return SymbolFetchResult(
        symbol=symbol,
        yahoo_symbol=yahoo_symbol,
        fundamentals=fundamentals,
        shares=shares,
        failures=failures,
        used_share_fallback=used_share_fallback,
    )


def _safe_fetch_statement(
    fetcher,
    symbol: str,
    stage: str,
    failures: list[dict[str, str]],
    **kwargs,
) -> pd.DataFrame:
    try:
        return _coerce_statement_table(fetcher(**kwargs))
    except Exception as exc:
        failures.append({"symbol": symbol, "stage": stage, "message": str(exc)})
        return pd.DataFrame()


def _safe_fetch_shares(
    ticker,
    symbol: str,
    config: DatasetBuildConfig,
    failures: list[dict[str, str]],
) -> pd.DataFrame:
    try:
        shares = ticker.get_shares_full(
            start=config.start_date,
            end=_inclusive_end_date(config.end_date),
        )
        return _coerce_shares_history(symbol, shares)
    except Exception as exc:
        failures.append({"symbol": symbol, "stage": "shares_full", "message": str(exc)})
        return pd.DataFrame(columns=["symbol", "date", "shares_outstanding"])


def _safe_fetch_share_fallback(
    ticker,
    symbol: str,
    failures: list[dict[str, str]],
) -> float | None:
    try:
        info = ticker.get_info()
    except Exception as exc:
        failures.append({"symbol": symbol, "stage": "info", "message": str(exc)})
        return None
    value = info.get("sharesOutstanding")
    if value is None:
        return None
    try:
        return float(value)
    except Exception:
        return None


def _coerce_statement_table(statement: Any) -> pd.DataFrame:
    if statement is None:
        return pd.DataFrame()
    if isinstance(statement, dict):
        frame = pd.DataFrame(statement)
    else:
        frame = pd.DataFrame(statement)
    if frame.empty:
        return pd.DataFrame()
    frame = frame.copy()
    frame.columns = pd.to_datetime(frame.columns, errors="coerce")
    frame = frame.loc[:, frame.columns.notna()]
    if frame.empty:
        return pd.DataFrame()
    frame = frame.T.reset_index().rename(columns={"index": "report_date"})
    frame["report_date"] = _to_naive_datetime(frame["report_date"])
    frame.columns = [
        "report_date",
        *[str(column) for column in frame.columns[1:]],
    ]
    return frame.sort_values("report_date").drop_duplicates("report_date", keep="last")


def _coerce_shares_history(symbol: str, shares: Any) -> pd.DataFrame:
    if shares is None:
        return pd.DataFrame(columns=["symbol", "date", "shares_outstanding"])
    if isinstance(shares, pd.Series):
        frame = shares.rename("shares_outstanding").to_frame()
    else:
        frame = pd.DataFrame(shares).copy()
        if frame.empty:
            return pd.DataFrame(columns=["symbol", "date", "shares_outstanding"])
        if "shares_outstanding" not in frame.columns:
            numeric_columns = [
                column for column in frame.columns if pd.api.types.is_numeric_dtype(frame[column])
            ]
            if not numeric_columns:
                return pd.DataFrame(columns=["symbol", "date", "shares_outstanding"])
            frame = frame[[numeric_columns[0]]].rename(columns={numeric_columns[0]: "shares_outstanding"})
    frame = frame.reset_index()
    date_column = frame.columns[0]
    frame["date"] = _to_naive_datetime(frame[date_column])
    frame["symbol"] = symbol
    frame["shares_outstanding"] = pd.to_numeric(frame["shares_outstanding"], errors="coerce")
    return frame[["symbol", "date", "shares_outstanding"]].dropna(subset=["date", "shares_outstanding"])


def _build_fundamentals_frame(
    symbol: str,
    income_stmt: pd.DataFrame,
    balance_sheet: pd.DataFrame,
    cashflow: pd.DataFrame,
    shares_history: pd.DataFrame,
    lag_days: int,
) -> pd.DataFrame:
    income_metrics = _extract_metrics(income_stmt, INCOME_STATEMENT_ALIASES)
    balance_metrics = _extract_metrics(balance_sheet, BALANCE_SHEET_ALIASES)
    cashflow_metrics = _extract_metrics(cashflow, CASHFLOW_ALIASES)

    if "total_debt" not in balance_metrics.columns or balance_metrics["total_debt"].isna().all():
        debt_fallback = _sum_alias_columns(balance_sheet, DEBT_COMPONENT_ALIASES)
        if not debt_fallback.empty:
            balance_metrics = _merge_metric(balance_metrics, "total_debt", debt_fallback)

    if "capex" in cashflow_metrics.columns:
        cashflow_metrics["capex"] = cashflow_metrics["capex"].abs()

    if "free_cash_flow" not in cashflow_metrics.columns or cashflow_metrics["free_cash_flow"].isna().all():
        if {"operating_cash_flow", "capex"}.issubset(cashflow_metrics.columns):
            cashflow_metrics["free_cash_flow"] = (
                cashflow_metrics["operating_cash_flow"] - cashflow_metrics["capex"]
            )

    combined = _outer_merge_on_report_date([income_metrics, balance_metrics, cashflow_metrics])
    if combined.empty:
        return pd.DataFrame(
            columns=[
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
                "cash",
                "ebit",
            ]
        )

    if "shares_outstanding" not in combined.columns:
        combined["shares_outstanding"] = np.nan
    combined["shares_outstanding"] = _fill_shares_from_history(
        report_dates=combined["report_date"],
        current_values=combined["shares_outstanding"],
        shares_history=shares_history,
    )
    if "eps" not in combined.columns:
        combined["eps"] = np.nan
    if "net_income" in combined.columns:
        eps_fallback = combined["net_income"] / combined["shares_outstanding"].replace(0, np.nan)
        combined["eps"] = combined["eps"].fillna(eps_fallback)

    combined["symbol"] = symbol
    combined["available_date"] = combined["report_date"] + pd.to_timedelta(lag_days, unit="D")
    ordered_columns = [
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
        "cash",
        "ebit",
    ]
    for column in ordered_columns:
        if column not in combined.columns:
            combined[column] = np.nan
    combined = combined[ordered_columns]
    value_columns = [column for column in ordered_columns if column not in {"symbol", "report_date", "available_date"}]
    combined = combined.dropna(subset=value_columns, how="all")
    return combined.sort_values("report_date").reset_index(drop=True)


def _extract_metrics(frame: pd.DataFrame, aliases: dict[str, tuple[str, ...]]) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=["report_date", *aliases.keys()])
    extracted = pd.DataFrame({"report_date": frame["report_date"]})
    normalized_columns = {_normalize_label(column): column for column in frame.columns}
    for target, candidates in aliases.items():
        extracted[target] = _extract_first_match(frame, normalized_columns, candidates)
    return extracted


def _extract_first_match(
    frame: pd.DataFrame,
    normalized_columns: dict[str, str],
    candidates: tuple[str, ...],
) -> pd.Series:
    for candidate in candidates:
        actual_column = normalized_columns.get(_normalize_label(candidate))
        if actual_column:
            return pd.to_numeric(frame[actual_column], errors="coerce")
    return pd.Series(np.nan, index=frame.index, dtype=float)


def _sum_alias_columns(frame: pd.DataFrame, aliases: tuple[str, ...]) -> pd.Series:
    if frame.empty:
        return pd.Series(dtype=float)
    normalized_columns = {_normalize_label(column): column for column in frame.columns}
    matched_columns = [
        normalized_columns[_normalize_label(alias)]
        for alias in aliases
        if _normalize_label(alias) in normalized_columns
    ]
    if not matched_columns:
        return pd.Series(dtype=float)
    return frame[matched_columns].apply(pd.to_numeric, errors="coerce").sum(axis=1, min_count=1)


def _merge_metric(frame: pd.DataFrame, metric_name: str, values: pd.Series) -> pd.DataFrame:
    merged = frame.copy()
    merged[metric_name] = values
    return merged


def _outer_merge_on_report_date(frames: list[pd.DataFrame]) -> pd.DataFrame:
    usable = [frame for frame in frames if not frame.empty]
    if not usable:
        return pd.DataFrame()
    merged = usable[0]
    for frame in usable[1:]:
        merged = merged.merge(frame, on="report_date", how="outer")
    return merged.sort_values("report_date").drop_duplicates("report_date", keep="last")


def _fill_shares_from_history(
    report_dates: pd.Series,
    current_values: pd.Series,
    shares_history: pd.DataFrame,
) -> pd.Series:
    filled = pd.to_numeric(current_values, errors="coerce").copy()
    if shares_history.empty:
        return filled
    share_frame = shares_history[["date", "shares_outstanding"]].sort_values("date")
    lookup = pd.DataFrame({"report_date": _to_naive_datetime(report_dates)}).sort_values("report_date")
    merged = pd.merge_asof(
        lookup,
        share_frame,
        left_on="report_date",
        right_on="date",
        direction="backward",
    )
    fallback = pd.to_numeric(merged["shares_outstanding"], errors="coerce").ffill().bfill()
    return filled.fillna(fallback)


def _attach_market_cap(prices: pd.DataFrame, shares: pd.DataFrame) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    grouped_shares = {
        symbol: frame.sort_values("date")[["date", "shares_outstanding"]]
        for symbol, frame in shares.groupby("symbol", observed=True)
    }
    for symbol, price_group in prices.groupby("symbol", observed=True):
        group = price_group.sort_values("date").copy()
        share_frame = grouped_shares.get(symbol)
        if share_frame is None or share_frame.empty:
            group["market_cap"] = np.nan
        else:
            merged = pd.merge_asof(
                group,
                share_frame,
                on="date",
                direction="backward",
            )
            merged["shares_outstanding"] = (
                pd.to_numeric(merged["shares_outstanding"], errors="coerce").ffill().bfill()
            )
            merged["market_cap"] = merged["close"] * merged["shares_outstanding"]
            group = merged.drop(columns=["shares_outstanding"])
        frames.append(group)
    result = pd.concat(frames, ignore_index=True).sort_values(["symbol", "date"])
    return result[["date", "symbol", "close", "volume", "market_cap"]].reset_index(drop=True)


def _make_yahoo_symbol(symbol: str) -> str:
    return f"{symbol}.NS"


def _resolve_column(
    normalized_columns: dict[str, str],
    candidates: tuple[str, ...],
) -> str | None:
    for candidate in candidates:
        if candidate in normalized_columns:
            return normalized_columns[candidate]
    return None


def _normalize_label(value: Any) -> str:
    text = str(value).strip().lower()
    return "".join(character for character in text if character.isalnum())


def _first_non_empty(values: pd.Series) -> str:
    for value in values:
        text = str(value).strip()
        if text and text.lower() != "nan":
            return text
    return ""


def _to_naive_datetime(values: Any) -> pd.Series:
    converted = pd.to_datetime(values, errors="coerce")
    if getattr(converted.dt, "tz", None) is not None:
        converted = converted.dt.tz_localize(None)
    return converted


def _batched(values: list[str], size: int) -> list[list[str]]:
    return [values[index : index + size] for index in range(0, len(values), size)]


def _inclusive_end_date(value: str | None) -> str | None:
    if value is None:
        return None
    return str((pd.Timestamp(value) + pd.Timedelta(days=1)).date())
