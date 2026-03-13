from __future__ import annotations

import pandas as pd


def build_equal_weight_portfolio(
    factor_scores: pd.Series,
    eligibility_mask: pd.Series,
    top_n: int,
) -> pd.DataFrame:
    if factor_scores.index.names != ["date", "symbol"]:
        raise ValueError("factor_scores must have a MultiIndex of [date, symbol]")

    combined = pd.DataFrame(
        {
            "score": factor_scores,
            "is_eligible": eligibility_mask.astype(bool),
        }
    ).dropna(subset=["score"])
    combined = combined.loc[combined["is_eligible"]]

    rows: list[pd.DataFrame] = []
    for _, group in combined.groupby(level="date", observed=True):
        selection = group.sort_values("score", ascending=False).head(top_n)
        if selection.empty:
            continue
        weights = pd.Series(1.0 / len(selection), index=selection.index, name="weight")
        rows.append(weights.reset_index())

    if not rows:
        return pd.DataFrame(columns=["date", "symbol", "weight"]).set_index(["date", "symbol"])

    portfolio = pd.concat(rows, ignore_index=True).set_index(["date", "symbol"]).sort_index()
    return portfolio
