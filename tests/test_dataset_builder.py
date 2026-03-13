from __future__ import annotations

import pandas as pd

from quantpilot.dataset_builder import (
    _attach_market_cap,
    _build_fundamentals_frame,
    _normalize_universe_frame,
)


def test_normalize_universe_frame_maps_expected_columns():
    raw = pd.DataFrame(
        {
            "Symbol": ["ABC", "XYZ"],
            "Company Name": ["Alpha", "Xylon"],
            "Series": ["EQ", "EQ"],
        }
    )

    result = _normalize_universe_frame(raw, "nifty500")

    assert result.to_dict("records") == [
        {
            "symbol": "ABC",
            "company_name": "Alpha",
            "series": "EQ",
            "source_index": "nifty500",
        },
        {
            "symbol": "XYZ",
            "company_name": "Xylon",
            "series": "EQ",
            "source_index": "nifty500",
        },
    ]


def test_build_fundamentals_frame_fills_eps_and_available_date():
    income = pd.DataFrame(
        {
            "report_date": pd.to_datetime(["2024-03-31"]),
            "Total Revenue": [1000.0],
            "EBITDA": [200.0],
            "Net Income": [100.0],
        }
    )
    balance = pd.DataFrame(
        {
            "report_date": pd.to_datetime(["2024-03-31"]),
            "Total Debt": [300.0],
            "Stockholders Equity": [500.0],
            "Total Assets": [900.0],
        }
    )
    cashflow = pd.DataFrame(
        {
            "report_date": pd.to_datetime(["2024-03-31"]),
            "Operating Cash Flow": [150.0],
            "Capital Expenditure": [-50.0],
        }
    )
    shares = pd.DataFrame(
        {
            "symbol": ["ABC"],
            "date": pd.to_datetime(["2024-03-15"]),
            "shares_outstanding": [20.0],
        }
    )

    result = _build_fundamentals_frame("ABC", income, balance, cashflow, shares, lag_days=45)

    assert len(result) == 1
    assert result.loc[0, "eps"] == 5.0
    assert result.loc[0, "free_cash_flow"] == 100.0
    assert result.loc[0, "available_date"] == pd.Timestamp("2024-05-15")


def test_attach_market_cap_uses_latest_available_shares():
    prices = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-01", "2024-01-02"]),
            "symbol": ["ABC", "ABC"],
            "close": [10.0, 11.0],
            "volume": [100.0, 100.0],
        }
    )
    shares = pd.DataFrame(
        {
            "symbol": ["ABC"],
            "date": pd.to_datetime(["2023-12-31"]),
            "shares_outstanding": [5.0],
        }
    )

    result = _attach_market_cap(prices, shares)

    assert result["market_cap"].tolist() == [50.0, 55.0]
