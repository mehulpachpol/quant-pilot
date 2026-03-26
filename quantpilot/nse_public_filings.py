from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any
import xml.etree.ElementTree as ET

import pandas as pd
import requests

from quantpilot.nse_xbrl import (
    extract_facts_for_period,
    parse_filing_datetime,
    parse_xbrl_contexts,
)


DEFAULT_NSE_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "en-IN,en;q=0.9",
    "Referer": "https://www.nseindia.com/",
}


@dataclass(slots=True)
class NseFilingsConfig:
    pause_seconds: float = 0.05
    timeout_seconds: float = 20.0
    max_items_per_symbol: int = 250


def build_nse_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(DEFAULT_NSE_HEADERS)
    # Prime cookies
    session.get("https://www.nseindia.com", timeout=20)
    return session


def fetch_financial_results_index(
    session: requests.Session,
    symbol: str,
    *,
    period: str,
    index: str = "equities",
    config: NseFilingsConfig,
) -> list[dict[str, Any]]:
    url = "https://www.nseindia.com/api/corporates-financial-results"
    params = {"index": index, "symbol": symbol, "period": period}
    response = session.get(url, params=params, timeout=config.timeout_seconds)
    response.raise_for_status()
    items = response.json()
    if not isinstance(items, list):
        return []
    return items[: config.max_items_per_symbol]


def parse_quarterly_facts_from_item(
    session: requests.Session,
    item: dict[str, Any],
    *,
    config: NseFilingsConfig,
) -> dict[str, Any] | None:
    xbrl_url = item.get("xbrl")
    if not xbrl_url or xbrl_url.endswith("/-") or xbrl_url == "-":
        return None

    from_date = pd.to_datetime(item.get("fromDate"), errors="coerce")
    to_date = pd.to_datetime(item.get("toDate"), errors="coerce")
    if pd.isna(to_date):
        return None

    xml_text = _download_text(session, str(xbrl_url), config)
    root = ET.fromstring(xml_text)
    contexts = parse_xbrl_contexts(root)
    facts = extract_facts_for_period(
        root,
        contexts,
        end_date=pd.Timestamp(to_date),
        start_date=pd.Timestamp(from_date) if not pd.isna(from_date) else None,
        fact_names=[
            "RevenueFromOperations",
            "ProfitLossForPeriod",
            "ProfitOrLossAttributableToOwnersOfParent",
            "BasicEarningsLossPerShareFromContinuingOperations",
            "DilutedEarningsLossPerShareFromContinuingOperations",
        ],
    )

    filing_dt = parse_filing_datetime(item.get("filingDate")) or parse_filing_datetime(
        item.get("broadCastDate")
    )
    available_date = pd.Timestamp(filing_dt.date()) if filing_dt is not None else pd.NaT

    net_income = (
        facts.get("ProfitOrLossAttributableToOwnersOfParent")
        if facts.get("ProfitOrLossAttributableToOwnersOfParent") is not None
        else facts.get("ProfitLossForPeriod")
    )
    eps = facts.get("BasicEarningsLossPerShareFromContinuingOperations")
    eps_diluted = facts.get("DilutedEarningsLossPerShareFromContinuingOperations")

    time.sleep(config.pause_seconds)
    return {
        "symbol": str(item.get("symbol") or ""),
        "report_date": pd.Timestamp(to_date).normalize(),
        "available_date": available_date,
        "period": str(item.get("period") or ""),
        "consolidated": str(item.get("consolidated") or ""),
        "audited": str(item.get("audited") or ""),
        "indas": str(item.get("indAs") or ""),
        "revenue": facts.get("RevenueFromOperations"),
        "net_income": net_income,
        "eps_basic": eps,
        "eps_diluted": eps_diluted,
        "source_xbrl": str(xbrl_url),
    }


def parse_annual_facts_from_item(
    session: requests.Session,
    item: dict[str, Any],
    *,
    config: NseFilingsConfig,
) -> dict[str, Any] | None:
    xbrl_url = item.get("xbrl")
    if not xbrl_url or xbrl_url.endswith("/-") or xbrl_url == "-":
        return None

    from_date = pd.to_datetime(item.get("fromDate"), errors="coerce")
    to_date = pd.to_datetime(item.get("toDate"), errors="coerce")
    if pd.isna(to_date):
        return None

    xml_text = _download_text(session, str(xbrl_url), config)
    root = ET.fromstring(xml_text)
    contexts = parse_xbrl_contexts(root)

    # Duration facts: start+end for full year.
    duration = extract_facts_for_period(
        root,
        contexts,
        end_date=pd.Timestamp(to_date),
        start_date=pd.Timestamp(from_date) if not pd.isna(from_date) else None,
        fact_names=[
            "CashFlowsFromUsedInOperatingActivities",
            "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
            "PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities",
            "RevenueFromOperations",
            "ProfitLossForPeriod",
        ],
    )
    # Instant facts: balance sheet at year end.
    instant = extract_facts_for_period(
        root,
        contexts,
        end_date=pd.Timestamp(to_date),
        start_date=None,
        fact_names=[
            "Assets",
            "Equity",
            "BorrowingsCurrent",
            "BorrowingsNoncurrent",
            "CashAndCashEquivalents",
            "EquityShareCapital",
            "FaceValueOfEquityShareCapital",
            "PaidUpValueOfEquityShareCapital",
        ],
    )

    filing_dt = parse_filing_datetime(item.get("filingDate")) or parse_filing_datetime(
        item.get("broadCastDate")
    )
    available_date = pd.Timestamp(filing_dt.date()) if filing_dt is not None else pd.NaT

    borrowings = 0.0
    for key in ("BorrowingsCurrent", "BorrowingsNoncurrent"):
        if instant.get(key) is not None:
            borrowings += float(instant[key])
    total_debt = borrowings if borrowings != 0.0 else None

    capex = None
    capex_candidates = []
    for key in (
        "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
        "PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities",
    ):
        if duration.get(key) is not None:
            capex_candidates.append(abs(float(duration[key])))
    if capex_candidates:
        capex = float(sum(capex_candidates))

    operating_cf = duration.get("CashFlowsFromUsedInOperatingActivities")
    free_cf = None
    if operating_cf is not None and capex is not None:
        free_cf = float(operating_cf) - float(capex)

    shares_outstanding = None
    paid_up = instant.get("PaidUpValueOfEquityShareCapital") or instant.get("EquityShareCapital")
    face = instant.get("FaceValueOfEquityShareCapital")
    if paid_up is not None and face not in (None, 0.0):
        try:
            shares_outstanding = float(paid_up) / float(face)
        except Exception:
            shares_outstanding = None

    time.sleep(config.pause_seconds)
    return {
        "symbol": str(item.get("symbol") or ""),
        "report_date": pd.Timestamp(to_date).normalize(),
        "available_date": available_date,
        "period": str(item.get("period") or ""),
        "consolidated": str(item.get("consolidated") or ""),
        "audited": str(item.get("audited") or ""),
        "indas": str(item.get("indAs") or ""),
        "revenue": duration.get("RevenueFromOperations"),
        "net_income": duration.get("ProfitLossForPeriod"),
        "operating_cash_flow": operating_cf,
        "capex": capex,
        "free_cash_flow": free_cf,
        "total_assets": instant.get("Assets"),
        "equity": instant.get("Equity"),
        "total_debt": total_debt,
        "cash": instant.get("CashAndCashEquivalents"),
        "shares_outstanding": shares_outstanding,
        "source_xbrl": str(xbrl_url),
    }


def _download_text(session: requests.Session, url: str, config: NseFilingsConfig) -> str:
    response = session.get(url, timeout=config.timeout_seconds)
    response.raise_for_status()
    return response.text
