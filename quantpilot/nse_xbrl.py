from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re
from typing import Iterable
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd


_NS_RE = re.compile(r"^\{[^}]+\}")


@dataclass(frozen=True, slots=True)
class XbrlContext:
    context_id: str
    start_date: pd.Timestamp | None
    end_date: pd.Timestamp | None
    instant_date: pd.Timestamp | None


def parse_xbrl_contexts(root: ET.Element) -> dict[str, XbrlContext]:
    contexts: dict[str, XbrlContext] = {}
    for ctx in root.findall(".//{*}context"):
        ctx_id = ctx.attrib.get("id")
        if not ctx_id:
            continue
        period = ctx.find(".//{*}period")
        start = end = instant = None
        if period is not None:
            start_el = period.find(".//{*}startDate")
            end_el = period.find(".//{*}endDate")
            instant_el = period.find(".//{*}instant")
            if start_el is not None and start_el.text:
                start = pd.to_datetime(start_el.text, errors="coerce")
            if end_el is not None and end_el.text:
                end = pd.to_datetime(end_el.text, errors="coerce")
            if instant_el is not None and instant_el.text:
                instant = pd.to_datetime(instant_el.text, errors="coerce")
        contexts[ctx_id] = XbrlContext(
            context_id=ctx_id,
            start_date=_to_ts(start),
            end_date=_to_ts(end),
            instant_date=_to_ts(instant),
        )
    _infer_missing_one_contexts(root, contexts)
    return contexts


def _infer_missing_one_contexts(root: ET.Element, contexts: dict[str, XbrlContext]) -> None:
    # Some NSE iXBRL instances reference `contextRef="OneD"` without defining an explicit `<context id="OneD">`.
    # They instead provide the period via metadata facts (DateOfStart/EndOfReportingPeriod).
    if "OneD" not in contexts:
        start = end = None
        for el in root.iter():
            if el.attrib.get("contextRef") != "OneD":
                continue
            tag = _strip_ns(el.tag)
            if tag == "DateOfStartOfReportingPeriod" and el.text:
                start = pd.to_datetime(el.text, errors="coerce")
            elif tag == "DateOfEndOfReportingPeriod" and el.text:
                end = pd.to_datetime(el.text, errors="coerce")
        if start is not None and end is not None and not (pd.isna(start) or pd.isna(end)):
            contexts["OneD"] = XbrlContext(
                context_id="OneD",
                start_date=_to_ts(start),
                end_date=_to_ts(end),
                instant_date=None,
            )


def extract_facts_for_period(
    root: ET.Element,
    contexts: dict[str, XbrlContext],
    *,
    end_date: pd.Timestamp,
    start_date: pd.Timestamp | None = None,
    fact_names: Iterable[str],
) -> dict[str, float]:
    wanted = set(fact_names)
    by_name: dict[str, list[tuple[int, float]]] = {name: [] for name in wanted}

    end_date = pd.Timestamp(end_date).normalize()
    start_norm = pd.Timestamp(start_date).normalize() if start_date is not None else None

    for el in root.iter():
        tag = _strip_ns(el.tag)
        if tag not in wanted:
            continue
        ctx_id = el.attrib.get("contextRef")
        if not ctx_id or ctx_id not in contexts:
            continue
        ctx = contexts[ctx_id]

        ctx_end = (ctx.instant_date or ctx.end_date)
        if ctx_end is None or ctx_end.normalize() != end_date:
            continue
        if start_norm is not None:
            # Prefer exact start/end match when possible, but allow end-only contexts as fallback.
            if ctx.start_date is not None and ctx.start_date.normalize() != start_norm:
                continue

        value = _coerce_float(el.text)
        if value is None:
            continue
        # Prefer facts with more specific contexts (start+end beats end-only).
        specificity = 2 if (ctx.start_date is not None and ctx.end_date is not None) else 1
        by_name[tag].append((specificity, float(value)))

    extracted: dict[str, float] = {}
    for name, candidates in by_name.items():
        if not candidates:
            continue
        candidates.sort(key=lambda pair: pair[0], reverse=True)
        extracted[name] = candidates[0][1]
    return extracted


def parse_filing_datetime(value: str | None) -> pd.Timestamp | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y %H:%M", "%d-%b-%Y"):
        try:
            return pd.Timestamp(datetime.strptime(text, fmt))
        except Exception:
            continue
    for fmt in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y %H:%M"):
        try:
            return pd.Timestamp(datetime.strptime(text.replace("-", " "), fmt))
        except Exception:
            continue
    return None


def _strip_ns(tag: str) -> str:
    return _NS_RE.sub("", tag)


def _coerce_float(value: str | None) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except Exception:
        return None


def _to_ts(value) -> pd.Timestamp | None:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    try:
        ts = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(ts):
        return None
    return ts
