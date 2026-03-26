from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st


INR_CRORE = 10_000_000.0


@dataclass(frozen=True, slots=True)
class DataPaths:
    quarterly: Path
    annual: Path
    fundamentals: Path
    prices: Path
    benchmark: Path


def _paths(data_dir: Path) -> DataPaths:
    return DataPaths(
        quarterly=data_dir / "quarterly_results_combined.parquet",
        annual=data_dir / "nse_annual_financials.parquet",
        fundamentals=data_dir / "fundamentals.parquet",
        prices=data_dir / "prices.parquet",
        benchmark=data_dir / "benchmark.parquet",
    )


@st.cache_data(show_spinner=False)
def load_quarterly(path: str) -> pd.DataFrame:
    df = pd.read_parquet(path)
    df["symbol"] = df["symbol"].astype(str)
    df["report_date"] = pd.to_datetime(df["report_date"], errors="coerce")
    for col in ("available_date", "available_date_nse"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df.dropna(subset=["symbol", "report_date"]).sort_values(["symbol", "report_date"]).reset_index(
        drop=True
    )


@st.cache_data(show_spinner=False)
def load_annual(path: str) -> pd.DataFrame:
    if not Path(path).exists():
        return pd.DataFrame()
    df = pd.read_parquet(path)
    df["symbol"] = df["symbol"].astype(str)
    df["report_date"] = pd.to_datetime(df["report_date"], errors="coerce")
    if "available_date" in df.columns:
        df["available_date"] = pd.to_datetime(df["available_date"], errors="coerce")
    return df.dropna(subset=["symbol", "report_date"]).sort_values(["symbol", "report_date"]).reset_index(
        drop=True
    )


@st.cache_data(show_spinner=False)
def load_prices_for_symbol(path: str, symbol: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        return pd.DataFrame()
    try:
        df = pd.read_parquet(p, filters=[("symbol", "==", symbol)])
    except Exception:
        df = pd.read_parquet(p)
        df = df.loc[df["symbol"].astype(str) == symbol]
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    return df


@st.cache_data(show_spinner=False)
def load_benchmark(path: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_parquet(p)
    df["date"] = pd.to_datetime(df.get("date"), errors="coerce")
    df["close"] = pd.to_numeric(df.get("close"), errors="coerce")
    df = df.dropna(subset=["date", "close"]).sort_values("date").reset_index(drop=True)
    df["returns"] = df["close"].pct_change()
    return df


@st.cache_data(show_spinner=False)
def load_prices_recent(path: str, start_date: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        return pd.DataFrame()
    start = pd.Timestamp(start_date)
    try:
        df = pd.read_parquet(p, filters=[("date", ">=", start)])
    except Exception:
        df = pd.read_parquet(p)
        df["date"] = pd.to_datetime(df.get("date"), errors="coerce")
        df = df.loc[df["date"] >= start]
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df.get("date"), errors="coerce")
    df["symbol"] = df["symbol"].astype(str)
    df["close"] = pd.to_numeric(df.get("close"), errors="coerce")
    df = df.dropna(subset=["date", "symbol", "close"]).sort_values(["symbol", "date"]).reset_index(drop=True)
    return df


def _metric_block(df: pd.DataFrame, metric: str, title: str) -> None:
    s = pd.to_numeric(df.get(metric), errors="coerce")
    dates = pd.to_datetime(df["report_date"], errors="coerce")
    if s is None or s.isna().all():
        st.info(f"No data for `{metric}`.")
        return

    is_eps = metric.lower() == "eps"
    scale = 1.0 if is_eps else INR_CRORE
    unit = "" if is_eps else " Cr"
    display_title = title if is_eps else f"{title} (INR Cr)"

    s_scaled = s / scale
    yoy = s.pct_change(4) * 100.0
    qoq = s.pct_change(1) * 100.0

    colA, colB, colC = st.columns(3)
    last = s_scaled.dropna().iloc[-1]
    with colA:
        st.metric(f"{display_title} (Latest)", f"{last:,.2f}{unit}")
    with colB:
        v = yoy.dropna().iloc[-1] if yoy.notna().any() else np.nan
        st.metric("YoY %", f"{v:.2f}%" if pd.notna(v) else "NA")
    with colC:
        v = qoq.dropna().iloc[-1] if qoq.notna().any() else np.nan
        st.metric("QoQ %", f"{v:.2f}%" if pd.notna(v) else "NA")

    fig, ax = plt.subplots(figsize=(9, 3.4), dpi=140)
    ax.bar(dates, s_scaled, width=55)
    ax.set_title(f"{display_title} by Quarter")
    ax.grid(True, axis="y", alpha=0.25)
    fig.autofmt_xdate()
    st.pyplot(fig, clear_figure=True)

    fig2, ax2 = plt.subplots(figsize=(9, 3.0), dpi=140)
    ax2.plot(dates, yoy, marker="o", linewidth=1.5)
    ax2.axhline(0.0, color="black", linewidth=0.8, alpha=0.6)
    ax2.set_title(f"{title} YoY % (4-quarter change)")
    ax2.grid(True, axis="y", alpha=0.25)
    fig2.autofmt_xdate()
    st.pyplot(fig2, clear_figure=True)


def _missingness_heatmap(df: pd.DataFrame, cols: list[str]) -> None:
    cols = [c for c in cols if c in df.columns]
    if not cols:
        return
    mat = df[cols].isna().to_numpy().astype(float)
    fig, ax = plt.subplots(figsize=(9, 1.6 + 0.25 * len(cols)), dpi=140)
    ax.imshow(mat.T, aspect="auto", interpolation="nearest", cmap="Greys")
    ax.set_yticks(range(len(cols)))
    ax.set_yticklabels(cols)
    ax.set_xticks([])
    ax.set_title("Missingness (white = present, black = missing)")
    st.pyplot(fig, clear_figure=True)


def _rsi(close: pd.Series, window: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.rolling(window, min_periods=window).mean()
    avg_loss = loss.rolling(window, min_periods=window).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    return 100.0 - (100.0 / (1.0 + rs))


def _clamp(x: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, x)))


def _scale_to_0_100(x: float, lo: float, hi: float) -> float:
    if not np.isfinite(x):
        return float("nan")
    if hi == lo:
        return 50.0
    z = (x - lo) / (hi - lo)
    return 100.0 * _clamp(z, 0.0, 1.0)


def _market_mood_panel(benchmark: pd.DataFrame, prices_recent: pd.DataFrame) -> None:
    st.caption("Derived from benchmark trend/vol/drawdown plus universe breadth (no fundamentals).")
    if benchmark.empty:
        st.info("Benchmark file missing or empty (`data/benchmark.parquet`).")
        return
    if prices_recent.empty:
        st.info("Prices file missing or empty (`data/prices.parquet`).")
        return

    bench = benchmark.copy()
    end_date = min(bench["date"].max(), prices_recent["date"].max())
    bench = bench.loc[bench["date"] <= end_date].sort_values("date").reset_index(drop=True)
    if bench.empty:
        st.info("Benchmark has no rows up to the latest price date.")
        return
    end_date = bench["date"].max()

    close = bench["close"]
    ma20 = close.rolling(20, min_periods=20).mean()
    ma50 = close.rolling(50, min_periods=50).mean()
    ma200 = close.rolling(200, min_periods=200).mean()

    c = float(close.iloc[-1])
    snap = [
        {"Metric": "As of", "Value": str(end_date.date())},
        {"Metric": "Benchmark Close", "Value": f"{c:,.2f}"},
    ]
    for name, series in [("MA20", ma20), ("MA50", ma50), ("MA200", ma200)]:
        v = float(series.iloc[-1]) if pd.notna(series.iloc[-1]) else float("nan")
        if np.isfinite(v) and v != 0:
            snap.append({"Metric": name, "Value": f"{v:,.2f} ({(c / v - 1.0):.2%} vs MA)"})
        else:
            snap.append({"Metric": name, "Value": "NA"})

    st.subheader("Benchmark Snapshot (Non-Graphical)")
    st.dataframe(pd.DataFrame(snap), use_container_width=True, hide_index=True)

    windows = [("7d", 7), ("30d", 30), ("90d", 90), ("1y", 252)]
    rows = []
    for label, n in windows:
        if len(bench) < n + 2:
            rows.append({"Timeframe": label, "Regime": "NA"})
            continue

        start_date = bench["date"].iloc[-(n + 1)]
        bw = bench.loc[(bench["date"] >= start_date) & (bench["date"] <= end_date)].copy()
        bench_ret = float(bw["close"].iloc[-1] / bw["close"].iloc[0] - 1.0)

        bret_series = pd.to_numeric(bw["returns"], errors="coerce").dropna()
        bench_vol = float(bret_series.std() * np.sqrt(252)) if len(bret_series) >= 5 else float("nan")

        peak = bw["close"].cummax()
        dd = (bw["close"] / peak - 1.0).min()
        bench_dd = float(dd) if pd.notna(dd) else float("nan")

        px = prices_recent.loc[(prices_recent["date"] >= start_date) & (prices_recent["date"] <= end_date)]
        breadth_pos = float("nan")
        med_ret = float("nan")
        if not px.empty:
            g = px.groupby("symbol", observed=True)
            first = pd.to_numeric(g.first()["close"], errors="coerce")
            last = pd.to_numeric(g.last()["close"], errors="coerce")
            rets = (last / first - 1.0).replace([np.inf, -np.inf], np.nan).dropna()
            if len(rets):
                breadth_pos = float((rets > 0).mean())
                med_ret = float(rets.median())

        # Three indices (0..100) per timeframe:
        # 1) Momentum Index (benchmark return)
        mom_lo, mom_hi = (-0.20, 0.30) if n <= 30 else (-0.30, 0.50)
        momentum_idx = _scale_to_0_100(bench_ret, lo=mom_lo, hi=mom_hi)
        # 2) Breadth Index (share of stocks up)
        breadth_idx = float(breadth_pos * 100.0) if np.isfinite(breadth_pos) else float("nan")
        # 3) Risk Index (less drawdown => higher)
        risk_idx = _scale_to_0_100(bench_dd, lo=-0.35, hi=0.0)

        mood = float("nan")
        if np.isfinite(momentum_idx) and np.isfinite(breadth_idx) and np.isfinite(risk_idx):
            mood = float(_clamp(0.40 * momentum_idx + 0.40 * breadth_idx + 0.20 * risk_idx, 0.0, 100.0))

        if np.isfinite(mood):
            regime = "Bull" if mood >= 60 else ("Bear" if mood <= 40 else "Neutral")
        else:
            regime = "NA"

        rows.append(
            {
                "Timeframe": label,
                "Benchmark return": bench_ret,
                "Breadth +ve": breadth_pos,
                "Median stock return": med_ret,
                "Benchmark max drawdown": bench_dd,
                "Benchmark vol (ann.)": bench_vol,
                "Momentum Index": momentum_idx,
                "Breadth Index": breadth_idx,
                "Risk Index": risk_idx,
                "Mood Score": mood,
                "Regime": regime,
            }
        )

    st.subheader("Market Mood Table (Non-Graphical)")
    mood_df = pd.DataFrame(rows)
    show = mood_df.copy()
    for col in ["Benchmark return", "Breadth +ve", "Median stock return", "Benchmark max drawdown", "Benchmark vol (ann.)"]:
        if col in show.columns:
            show[col] = show[col].apply(lambda x: f"{x:.2%}" if np.isfinite(x) else "NA")
    for col in ["Momentum Index", "Breadth Index", "Risk Index", "Mood Score"]:
        if col in show.columns:
            show[col] = show[col].apply(lambda x: f"{x:.1f}" if np.isfinite(x) else "NA")
    st.dataframe(show, use_container_width=True, hide_index=True)

    # Headline moods.
    by_tf = {r.get("Timeframe"): r for r in rows}
    colA, colB, colC, colD = st.columns(4)
    with colA:
        v = by_tf.get("7d", {}).get("Mood Score", np.nan)
        st.metric("Mood 7d", f"{v:.1f}" if np.isfinite(v) else "NA")
    with colB:
        v = by_tf.get("30d", {}).get("Mood Score", np.nan)
        st.metric("Mood 30d", f"{v:.1f}" if np.isfinite(v) else "NA")
    with colC:
        v = by_tf.get("90d", {}).get("Mood Score", np.nan)
        st.metric("Mood 90d", f"{v:.1f}" if np.isfinite(v) else "NA")
    with colD:
        v = by_tf.get("1y", {}).get("Mood Score", np.nan)
        st.metric("Mood 1y", f"{v:.1f}" if np.isfinite(v) else "NA")


def _technical_snapshot(prices: pd.DataFrame) -> None:
    if prices.empty or "close" not in prices.columns:
        st.info("No price data available.")
        return
    df = prices.copy()
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    df["volume"] = pd.to_numeric(df.get("volume"), errors="coerce")
    df["market_cap"] = pd.to_numeric(df.get("market_cap"), errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "close"]).sort_values("date").reset_index(drop=True)

    close = df["close"]
    ret = close.pct_change()

    ma20 = close.rolling(20, min_periods=20).mean()
    ma50 = close.rolling(50, min_periods=50).mean()
    ma200 = close.rolling(200, min_periods=200).mean()
    rsi14 = _rsi(close, 14)

    def _r(n: int) -> float:
        return float(close.iloc[-1] / close.iloc[-(n + 1)] - 1.0) if len(close) >= (n + 2) else float("nan")

    snap = {
        "Close": float(close.iloc[-1]),
        "Return 1d": float(ret.iloc[-1]) if pd.notna(ret.iloc[-1]) else float("nan"),
        "Return 5d": _r(5),
        "Return 20d": _r(20),
        "Return 63d": _r(63),
        "Return 126d": _r(126),
        "Return 252d": _r(252),
        "Vol 63d (ann.)": float(ret.rolling(63, min_periods=21).std().iloc[-1] * np.sqrt(252)),
        "Vol 252d (ann.)": float(ret.rolling(252, min_periods=63).std().iloc[-1] * np.sqrt(252)),
        "RSI 14": float(rsi14.iloc[-1]) if pd.notna(rsi14.iloc[-1]) else float("nan"),
        "MA 20": float(ma20.iloc[-1]) if pd.notna(ma20.iloc[-1]) else float("nan"),
        "MA 50": float(ma50.iloc[-1]) if pd.notna(ma50.iloc[-1]) else float("nan"),
        "MA 200": float(ma200.iloc[-1]) if pd.notna(ma200.iloc[-1]) else float("nan"),
    }

    # Momentum score: simple heuristic 0..100 (non-investment advice; for debugging/analytics).
    c = float(close.iloc[-1])
    m20 = float(ma20.iloc[-1]) if pd.notna(ma20.iloc[-1]) else float("nan")
    m50 = float(ma50.iloc[-1]) if pd.notna(ma50.iloc[-1]) else float("nan")
    m200 = float(ma200.iloc[-1]) if pd.notna(ma200.iloc[-1]) else float("nan")

    r63 = snap["Return 63d"]
    r252 = snap["Return 252d"]

    score_components = []
    score = 0.0

    r252_s = _scale_to_0_100(r252, -0.30, 0.60) * 0.40
    score_components.append(("Return 252d", r252, r252_s, 40))
    score += r252_s

    r63_s = _scale_to_0_100(r63, -0.15, 0.30) * 0.20
    score_components.append(("Return 63d", r63, r63_s, 20))
    score += r63_s

    trend_points = 0.0
    if np.isfinite(m200) and c > m200:
        trend_points += 10.0
    if np.isfinite(m50) and np.isfinite(m200) and m50 > m200:
        trend_points += 10.0
    if np.isfinite(m20) and np.isfinite(m50) and m20 > m50:
        trend_points += 10.0
    score_components.append(("Trend (MA alignment)", trend_points, trend_points, 30))
    score += trend_points

    rsi = snap["RSI 14"]
    # Prefer RSI in 45..70 range; penalize extremes.
    rsi_score = float("nan")
    if np.isfinite(rsi):
        if rsi < 30:
            rsi_score = _scale_to_0_100(rsi, 10, 30) * 0.10
        elif rsi <= 70:
            rsi_score = _scale_to_0_100(rsi, 45, 70) * 0.10
        else:
            rsi_score = _scale_to_0_100(100 - rsi, 0, 30) * 0.10
    score_components.append(("RSI 14 (range preference)", rsi, rsi_score, 10))
    if np.isfinite(rsi_score):
        score += rsi_score

    score = float(_clamp(score, 0.0, 100.0))

    colA, colB, colC, colD = st.columns(4)
    with colA:
        st.metric("Momentum Score (0-100)", f"{score:.1f}")
    with colB:
        st.metric("Close", f"{c:,.2f}")
    with colC:
        st.metric("Return 252d", f"{r252:.2%}" if np.isfinite(r252) else "NA")
    with colD:
        st.metric("Vol 252d (ann.)", f"{snap['Vol 252d (ann.)']:.2%}" if np.isfinite(snap["Vol 252d (ann.)"]) else "NA")

    st.subheader("Moving Averages (Non-Graphical)")
    ma_table = pd.DataFrame(
        [
            {"MA": "MA20", "Value": snap["MA 20"], "Pct Above": (c / snap["MA 20"] - 1.0) if np.isfinite(snap["MA 20"]) else np.nan},
            {"MA": "MA50", "Value": snap["MA 50"], "Pct Above": (c / snap["MA 50"] - 1.0) if np.isfinite(snap["MA 50"]) else np.nan},
            {"MA": "MA200", "Value": snap["MA 200"], "Pct Above": (c / snap["MA 200"] - 1.0) if np.isfinite(snap["MA 200"]) else np.nan},
        ]
    )
    st.dataframe(
        ma_table.style.format({"Value": "{:,.2f}", "Pct Above": "{:.2%}"}),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Returns and Risk (Non-Graphical)")
    rr = pd.DataFrame(
        [
            {"Metric": "Return 1d", "Value": snap["Return 1d"]},
            {"Metric": "Return 5d", "Value": snap["Return 5d"]},
            {"Metric": "Return 20d", "Value": snap["Return 20d"]},
            {"Metric": "Return 63d", "Value": snap["Return 63d"]},
            {"Metric": "Return 126d", "Value": snap["Return 126d"]},
            {"Metric": "Return 252d", "Value": snap["Return 252d"]},
            {"Metric": "Vol 63d (ann.)", "Value": snap["Vol 63d (ann.)"]},
            {"Metric": "Vol 252d (ann.)", "Value": snap["Vol 252d (ann.)"]},
            {"Metric": "RSI 14", "Value": snap["RSI 14"]},
        ]
    )
    def _fmt_row(metric: str, val: float) -> str:
        if not np.isfinite(val):
            return "NA"
        if metric.startswith("Return") or metric.startswith("Vol"):
            return f"{val:.2%}"
        return f"{val:.2f}"

    rr["Display"] = [ _fmt_row(m, v) for m, v in zip(rr["Metric"], rr["Value"]) ]
    st.dataframe(rr[["Metric", "Display"]], use_container_width=True, hide_index=True)

    st.subheader("Momentum Score Breakdown")
    comp_df = pd.DataFrame(
        [
            {"Component": name, "Raw": raw, "Points (0-100 scale)": pts, "Weight": weight}
            for (name, raw, pts, weight) in score_components
        ]
    )
    st.dataframe(comp_df, use_container_width=True, hide_index=True)


def _fundamental_score_snapshot(qsym: pd.DataFrame) -> None:
    df = qsym.copy()
    df = df.sort_values("report_date").reset_index(drop=True)
    if df.empty:
        st.info("No quarterly fundamentals available.")
        return

    revenue = pd.to_numeric(df.get("revenue"), errors="coerce")
    eps = pd.to_numeric(df.get("eps"), errors="coerce")
    ebitda = pd.to_numeric(df.get("ebitda"), errors="coerce")
    net_income = pd.to_numeric(df.get("net_income"), errors="coerce")

    rev_yoy = revenue.pct_change(4)
    eps_yoy = eps.pct_change(4)
    ebitda_margin = ebitda / revenue.replace(0, np.nan)
    net_margin = net_income / revenue.replace(0, np.nan)

    # Latest values
    latest = {
        "Revenue (INR Cr)": float((revenue.dropna().iloc[-1] / INR_CRORE)) if revenue.notna().any() else float("nan"),
        "Revenue YoY %": float(rev_yoy.dropna().iloc[-1]) if rev_yoy.notna().any() else float("nan"),
        "EPS": float(eps.dropna().iloc[-1]) if eps.notna().any() else float("nan"),
        "EPS YoY %": float(eps_yoy.dropna().iloc[-1]) if eps_yoy.notna().any() else float("nan"),
        "EBITDA Margin %": float(ebitda_margin.dropna().iloc[-1]) if ebitda_margin.notna().any() else float("nan"),
        "Net Margin %": float(net_margin.dropna().iloc[-1]) if net_margin.notna().any() else float("nan"),
    }

    # Fundamental score: 0..100 heuristic
    score_components = []
    score = 0.0

    r = latest["Revenue YoY %"]
    e = latest["EPS YoY %"]
    em = latest["EBITDA Margin %"]
    nm = latest["Net Margin %"]

    r_s = _scale_to_0_100(r, -0.10, 0.30) * 0.35 if np.isfinite(r) else float("nan")
    score_components.append(("Revenue YoY", r, r_s, 35))
    if np.isfinite(r_s):
        score += r_s

    e_s = _scale_to_0_100(e, -0.20, 0.40) * 0.35 if np.isfinite(e) else float("nan")
    score_components.append(("EPS YoY", e, e_s, 35))
    if np.isfinite(e_s):
        score += e_s

    em_s = _scale_to_0_100(em, 0.05, 0.25) * 0.15 if np.isfinite(em) else float("nan")
    score_components.append(("EBITDA margin", em, em_s, 15))
    if np.isfinite(em_s):
        score += em_s

    # Margin expansion over 1y (delta)
    em_delta = float((ebitda_margin.diff(4)).dropna().iloc[-1]) if ebitda_margin.notna().sum() >= 6 else float("nan")
    md_s = _scale_to_0_100(em_delta, -0.05, 0.05) * 0.15 if np.isfinite(em_delta) else float("nan")
    score_components.append(("EBITDA margin delta (YoY)", em_delta, md_s, 15))
    if np.isfinite(md_s):
        score += md_s

    score = float(_clamp(score, 0.0, 100.0))

    colA, colB, colC, colD = st.columns(4)
    with colA:
        st.metric("Fundamental Score (0-100)", f"{score:.1f}")
    with colB:
        st.metric("Revenue (latest, Cr)", f"{latest['Revenue (INR Cr)']:,.2f}" if np.isfinite(latest["Revenue (INR Cr)"]) else "NA")
    with colC:
        st.metric("Revenue YoY", f"{latest['Revenue YoY %']:.2%}" if np.isfinite(latest["Revenue YoY %"]) else "NA")
    with colD:
        st.metric("EPS YoY", f"{latest['EPS YoY %']:.2%}" if np.isfinite(latest["EPS YoY %"]) else "NA")

    st.subheader("Fundamental Snapshot (Non-Graphical)")
    rows = [
        ("Revenue (INR Cr)", latest["Revenue (INR Cr)"], "{:,.2f}"),
        ("Revenue YoY %", latest["Revenue YoY %"], "{:.2%}"),
        ("EPS", latest["EPS"], "{:,.2f}"),
        ("EPS YoY %", latest["EPS YoY %"], "{:.2%}"),
        ("EBITDA margin %", latest["EBITDA Margin %"], "{:.2%}"),
        ("Net margin %", latest["Net Margin %"], "{:.2%}"),
    ]
    table = []
    for name, val, fmt in rows:
        if np.isfinite(val):
            disp = fmt.format(val)
        else:
            disp = "NA"
        table.append({"Metric": name, "Value": disp})
    st.dataframe(pd.DataFrame(table), use_container_width=True, hide_index=True)

    st.subheader("Fundamental Score Breakdown")
    comp_df = pd.DataFrame(
        [{"Component": n, "Raw": raw, "Points": pts, "Weight": w} for (n, raw, pts, w) in score_components]
    )
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    st.subheader("Consistency")
    # Helpful non-graphical diagnostics.
    eps_pos = int((eps.dropna() > 0).sum())
    eps_cnt = int(eps.notna().sum())
    rev_pos = int((revenue.dropna() > 0).sum())
    rev_cnt = int(revenue.notna().sum())
    st.write(
        f"EPS positive quarters: {eps_pos}/{max(1, eps_cnt)} | Revenue present quarters: {rev_pos}/{max(1, rev_cnt)}"
    )


def _normalize_series(df: pd.DataFrame, *, date_col: str, value_col: str) -> pd.DataFrame:
    out = df[[date_col, value_col]].copy()
    out[date_col] = pd.to_datetime(out[date_col], errors="coerce")
    out[value_col] = pd.to_numeric(out[value_col], errors="coerce")
    out = out.dropna(subset=[date_col, value_col]).sort_values(date_col).reset_index(drop=True)
    if out.empty:
        return out
    base = float(out[value_col].iloc[0])
    if not np.isfinite(base) or base == 0.0:
        out["norm"] = np.nan
    else:
        out["norm"] = 100.0 * (out[value_col] / base)
    return out


def _comparison_section(
    *,
    symbols: list[str],
    default_symbol: str,
    prices_path: str,
    benchmark_path: str,
) -> None:
    st.subheader("Price Comparison (Relative Strength)")

    # Independent state (not tied to the global ticker selection).
    if "cmp_mode" not in st.session_state:
        st.session_state["cmp_mode"] = "Ticker vs Nifty (benchmark)"
    if "cmp_tf" not in st.session_state:
        st.session_state["cmp_tf"] = "12m"
    if "cmp_a" not in st.session_state:
        st.session_state["cmp_a"] = default_symbol
    if "cmp_b" not in st.session_state:
        # Pick a deterministic alternative for convenience.
        st.session_state["cmp_b"] = next((s for s in symbols if s != default_symbol), default_symbol)

    mode = st.radio(
        "Compare",
        options=["Ticker vs Nifty (benchmark)", "Ticker vs Ticker"],
        horizontal=True,
        key="cmp_mode",
    )

    a_symbol = st.selectbox("Primary ticker", options=symbols, key="cmp_a")

    comparator_symbol: str | None = None
    benchmark = None
    if mode == "Ticker vs Ticker":
        other_opts = [s for s in symbols if s != a_symbol]
        if st.session_state.get("cmp_b") == a_symbol and other_opts:
            st.session_state["cmp_b"] = other_opts[0]
        comparator_symbol = st.selectbox("Second ticker", options=other_opts, key="cmp_b")
    else:
        benchmark = load_benchmark(benchmark_path)

    tf_map = {
        "1w": 7,
        "1m": 30,
        "3m": 90,
        "6m": 182,
        "12m": 365,
        "2y": 730,
        "3y": 1095,
        "5y": 1825,
    }
    tf = st.radio(
        "Timeframe",
        options=list(tf_map.keys()),
        horizontal=True,
        key="cmp_tf",
    )
    days = tf_map[tf]

    a = load_prices_for_symbol(prices_path, a_symbol)
    if a.empty:
        st.info("No price data for selected ticker.")
        return

    if comparator_symbol is not None:
        b = load_prices_for_symbol(prices_path, comparator_symbol)
        if b.empty:
            st.info("No price data for second ticker.")
            return
        b_label = comparator_symbol
        b_df = b.rename(columns={"date": "date", "close": "close_b"})[["date", "close_b"]].copy()
    else:
        if benchmark is None or benchmark.empty:
            st.info("No benchmark data available.")
            return
        b_label = "Nifty (benchmark)"
        b_df = benchmark.rename(columns={"close": "close_b"})[["date", "close_b"]].copy()

    a_df = a.rename(columns={"date": "date", "close": "close_a"})[["date", "close_a"]].copy()

    end_date = min(pd.to_datetime(a_df["date"]).max(), pd.to_datetime(b_df["date"]).max())
    start_date = pd.Timestamp(end_date) - pd.Timedelta(days=int(days))
    a_df = a_df.loc[pd.to_datetime(a_df["date"]) >= start_date]
    b_df = b_df.loc[pd.to_datetime(b_df["date"]) >= start_date]

    merged = (
        pd.merge(a_df, b_df, on="date", how="inner")
        .dropna(subset=["close_a", "close_b"])
        .sort_values("date")
        .reset_index(drop=True)
    )
    if len(merged) < 5:
        st.info("Not enough overlapping dates in the selected window to compare.")
        return

    an = _normalize_series(merged, date_col="date", value_col="close_a")
    bn = _normalize_series(merged, date_col="date", value_col="close_b")
    # an/bn retain same dates; take norm columns.
    comp = pd.DataFrame({"date": merged["date"], "a_norm": an["norm"], "b_norm": bn["norm"]})
    comp["rs"] = comp["a_norm"] / comp["b_norm"]

    # Quick metrics
    a_ret = float(merged["close_a"].iloc[-1] / merged["close_a"].iloc[0] - 1.0)
    b_ret = float(merged["close_b"].iloc[-1] / merged["close_b"].iloc[0] - 1.0)
    rs_change = float(comp["rs"].iloc[-1] / comp["rs"].iloc[0] - 1.0) if comp["rs"].notna().all() else float("nan")

    colA, colB, colC, colD = st.columns(4)
    with colA:
        st.metric(f"{a_symbol} return ({tf})", f"{a_ret:.2%}")
    with colB:
        st.metric(f"{b_label} return ({tf})", f"{b_ret:.2%}")
    with colC:
        st.metric("Excess (pp)", f"{(a_ret - b_ret) * 100.0:.1f}")
    with colD:
        st.metric("RS change", f"{rs_change:.2%}" if np.isfinite(rs_change) else "NA")

    fig, ax = plt.subplots(figsize=(9.5, 3.6), dpi=140)
    ax.plot(comp["date"], comp["a_norm"], linewidth=2.0, label=f"{a_symbol} (norm)")
    ax.plot(comp["date"], comp["b_norm"], linewidth=2.0, label=f"{b_label} (norm)")
    ax.set_title(f"Normalized Performance ({tf})")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="best")
    fig.autofmt_xdate()
    st.pyplot(fig, clear_figure=True)

    fig2, ax2 = plt.subplots(figsize=(9.5, 2.8), dpi=140)
    ax2.plot(comp["date"], comp["rs"], linewidth=2.0)
    ax2.axhline(comp["rs"].iloc[0], color="black", linewidth=0.8, alpha=0.5)
    ax2.set_title("Relative Strength (Ticker / Comparator) on Normalized Lines")
    ax2.grid(True, alpha=0.25)
    fig2.autofmt_xdate()
    st.pyplot(fig2, clear_figure=True)


def main() -> None:
    st.set_page_config(page_title="QuantPilot Analytics", layout="wide")
    st.title("QuantPilot: Ticker Analytics")

    data_dir = Path("data")
    p = _paths(data_dir)

    if not p.quarterly.exists():
        st.error(f"Missing file: {p.quarterly}")
        st.stop()

    quarterly = load_quarterly(str(p.quarterly))
    symbols = sorted(quarterly["symbol"].unique().tolist())
    default_symbol = "ASIANPAINT" if "ASIANPAINT" in symbols else (symbols[0] if symbols else "")

    if "selected_symbol" not in st.session_state:
        st.session_state["selected_symbol"] = default_symbol

    # Index / market mood section (independent of selected ticker).
    with st.expander("Index / Market Mood", expanded=True):
        benchmark = load_benchmark(str(p.benchmark))
        if not benchmark.empty:
            end = pd.Timestamp(benchmark["date"].max())
            start_recent = (end - pd.Timedelta(days=520)).date().isoformat()
        else:
            start_recent = "2010-01-01"
        prices_recent = load_prices_recent(str(p.prices), start_recent)
        _market_mood_panel(benchmark, prices_recent)

    with st.expander("Comparison", expanded=True):
        _comparison_section(
            symbols=symbols,
            default_symbol=default_symbol,
            prices_path=str(p.prices),
            benchmark_path=str(p.benchmark),
        )

    with st.sidebar:
        st.header("Ticker")
        st.selectbox("Select", options=symbols, key="selected_symbol")

    symbol = st.session_state.get("selected_symbol", default_symbol)
    if not symbol:
        st.info("No tickers available in quarterly results.")
        st.stop()

    qsym = quarterly.loc[quarterly["symbol"] == symbol].sort_values("report_date").reset_index(drop=True)
    st.subheader(symbol)
    st.caption(f"Quarter rows: {len(qsym)} | Range: {qsym['report_date'].min().date()} to {qsym['report_date'].max().date()}")

    tab1, tab2, tab3, tab4 = st.tabs(["Quarterly Bars", "Derived", "Prices", "Raw Tables"])

    with tab1:
        _missingness_heatmap(
            qsym,
            cols=[
                "revenue",
                "ebitda",
                "net_income",
                "eps",
                "revenue_nse",
                "net_income_nse",
                "eps_nse",
            ],
        )
        _metric_block(qsym, "revenue", "Revenue")
        _metric_block(qsym, "ebitda", "EBITDA")
        _metric_block(qsym, "net_income", "Net Income")
        _metric_block(qsym, "eps", "EPS")

    with tab2:
        st.subheader("Margins and Growth")
        df = qsym.copy()
        revenue = pd.to_numeric(df.get("revenue"), errors="coerce")
        ebitda = pd.to_numeric(df.get("ebitda"), errors="coerce")
        ni = pd.to_numeric(df.get("net_income"), errors="coerce")
        dates = pd.to_datetime(df["report_date"], errors="coerce")

        df["ebitda_margin"] = ebitda / revenue.replace(0, np.nan)
        df["net_margin"] = ni / revenue.replace(0, np.nan)
        df["revenue_yoy"] = revenue.pct_change(4)
        df["eps_yoy"] = pd.to_numeric(df.get("eps"), errors="coerce").pct_change(4)

        fig, ax = plt.subplots(figsize=(9, 3.2), dpi=140)
        ax.plot(dates, df["ebitda_margin"] * 100.0, marker="o", linewidth=1.5, label="EBITDA margin %")
        ax.plot(dates, df["net_margin"] * 100.0, marker="o", linewidth=1.5, label="Net margin %")
        ax.set_title("Margins (%)")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="best")
        fig.autofmt_xdate()
        st.pyplot(fig, clear_figure=True)

        fig2, ax2 = plt.subplots(figsize=(9, 3.0), dpi=140)
        ax2.plot(dates, df["revenue_yoy"] * 100.0, marker="o", linewidth=1.5, label="Revenue YoY %")
        ax2.plot(dates, df["eps_yoy"] * 100.0, marker="o", linewidth=1.5, label="EPS YoY %")
        ax2.axhline(0.0, color="black", linewidth=0.8, alpha=0.6)
        ax2.set_title("YoY Growth (%)")
        ax2.grid(True, alpha=0.25)
        ax2.legend(loc="best")
        fig2.autofmt_xdate()
        st.pyplot(fig2, clear_figure=True)

    with tab3:
        st.subheader("Prices (Non-Graphical Snapshot)")
        prices = load_prices_for_symbol(str(p.prices), symbol)
        _technical_snapshot(prices)
        st.divider()
        _fundamental_score_snapshot(qsym)

    with tab4:
        st.subheader("Quarterly (Combined)")
        qshow = qsym.copy()
        for col in [
            "revenue",
            "ebitda",
            "net_income",
            "revenue_nse",
            "net_income_nse",
        ]:
            if col in qshow.columns:
                qshow[col] = pd.to_numeric(qshow[col], errors="coerce") / INR_CRORE
        st.caption("Currency columns shown in INR crores (EPS stays as-is).")
        st.dataframe(qshow, use_container_width=True, hide_index=True)
        annual = load_annual(str(p.annual))
        if not annual.empty and symbol in set(annual["symbol"].unique()):
            st.subheader("Annual (NSE XBRL)")
            ashow = annual.loc[annual["symbol"] == symbol].sort_values("report_date").copy()
            for col in [
                "revenue",
                "net_income",
                "operating_cash_flow",
                "capex",
                "free_cash_flow",
                "total_assets",
                "equity",
                "total_debt",
                "cash",
            ]:
                if col in ashow.columns:
                    ashow[col] = pd.to_numeric(ashow[col], errors="coerce") / INR_CRORE
            st.dataframe(
                ashow,
                use_container_width=True,
                hide_index=True,
            )


if __name__ == "__main__":
    main()
