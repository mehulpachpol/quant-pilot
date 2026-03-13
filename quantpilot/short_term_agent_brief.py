from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

import pandas as pd

from quantpilot.short_term_features import available_short_term_features
from quantpilot.short_term_layout import DEFAULT_SHORT_TERM_RESEARCH_ROOT
from quantpilot.short_term_research import load_results_history
from quantpilot.short_term_strategy import load_strategy_spec


@dataclass(slots=True)
class AgentBriefConfig:
    strategy_path: Path
    results_path: Path
    research_log_path: Path
    output_dir: Path
    brief_path: Path
    top_keeps: int = 5
    recent_runs: int = 12


def build_agent_brief(config: AgentBriefConfig) -> Path:
    strategy = load_strategy_spec(config.strategy_path)
    results = _load_results(config.results_path)
    summary = _load_summary(config.output_dir / "short_term_summary.json")
    state = _load_json(config.output_dir / "autoresearch_state.json")
    features = available_short_term_features()
    family = config.strategy_path.parent.name
    strategy_path = _display_path(config.strategy_path)
    results_path = _display_path(config.results_path)
    research_log_path = _display_path(config.research_log_path)
    output_dir = _display_path(config.output_dir)
    program_path = _display_path(config.strategy_path.parent / "program.md")
    brief_path = _display_path(config.brief_path)

    lines = [
        "# Agent Brief",
        "",
        "Use this file as the starting context for the next LLM-driven research iteration.",
        "",
        "## Objective",
        "",
        "Improve the 30-trading-day Indian equity strategy using point-in-time historical data.",
        "",
        "Editable files:",
        f"- `{strategy_path}`",
        f"- `{research_log_path}`",
        "- `quantpilot/short_term_features.py` if a new derived feature is required",
        "",
        "Do not change the evaluation harness unless explicitly requested.",
        "",
        "## Current Strategy",
        "",
        f"- Name: `{strategy.name}`",
        f"- Description: {strategy.description}",
        f"- Portfolio size: `{strategy.portfolio_size}`",
        f"- Holding window: `{strategy.holding_days}` trading days",
        f"- Entry frequency: `{strategy.entry_frequency}`",
        f"- Filters: `{len(strategy.filters)}`",
        f"- Score terms: `{len(strategy.score_terms)}`",
    ]

    if summary:
        metric = summary.get("summary", {}).get("metric")
        avg_return = summary.get("summary", {}).get("average_total_return_30d")
        hit_rate = summary.get("summary", {}).get("hit_rate")
        best_rise = summary.get("summary", {}).get("best_rise_return_30d")
        num_vintages = summary.get("summary", {}).get("num_vintages")
        if metric is not None:
            lines.extend(
                [
                    "",
                    "## Current Best Metrics",
                    "",
                    f"- Metric: `{metric:.6f}`",
                    f"- Average 30d return: `{avg_return:.2%}`" if avg_return is not None else "- Average 30d return: n/a",
                    f"- Best rise 30d return: `{best_rise:.2%}`" if best_rise is not None else "- Best rise 30d return: n/a",
                    f"- Hit rate: `{hit_rate:.2%}`" if hit_rate is not None else "- Hit rate: n/a",
                    f"- Historical instances: `{num_vintages}`" if num_vintages is not None else "- Historical instances: n/a",
                ]
            )

    if state:
        lines.extend(
            [
                "",
                "## Autoresearch State",
                "",
                f"- Iterations completed: `{state.get('iterations_completed', 0)}`",
                f"- Improvements found: `{state.get('improvements', 0)}`",
                f"- State timestamp: `{state.get('timestamp_utc', 'n/a')}`",
            ]
        )

    if not results.empty:
        keeps = (
            results.loc[results["status"].astype(str) == "keep"]
            .sort_values("metric", ascending=False)
            .head(config.top_keeps)
        )
        recent = results.tail(config.recent_runs)
        lines.extend(
            [
                "",
                "## Top Keep Runs",
                "",
            ]
        )
        if keeps.empty:
            lines.append("- No keep runs logged yet.")
        else:
            for row in keeps.itertuples(index=False):
                lines.append(
                    f"- `{row.strategy_name}` metric `{float(row.metric):.6f}` avg30 `{float(row.avg_total_return_30d):.2%}` desc: {row.description}"
                )

        lines.extend(
            [
                "",
                "## Recent Runs",
                "",
            ]
        )
        for row in recent.itertuples(index=False):
            lines.append(
                f"- `{row.run_id}` `{row.status}` metric `{float(row.metric):.6f}` avg30 `{float(row.avg_total_return_30d):.2%}` desc: {row.description}"
            )

    lines.extend(
        [
            "",
            "## Available Features",
            "",
        ]
    )
    for name, description in sorted(features.items()):
        lines.append(f"- `{name}`: {description}")

    lines.extend(
        [
            "",
            "## Recommended Agent Workflow",
            "",
            f"1. Read `{program_path}`, `{strategy_path}`, `{results_path}`, and `{brief_path}`.",
            "2. Form one explicit hypothesis from recent outcomes.",
            f"3. Edit `{strategy_path}` and only add feature code if the hypothesis requires a new derived column.",
            (
                "4. Run: "
                f"`python -m quantpilot short-term-run --data-dir data --strategy-family {family} "
                f"--output-dir {output_dir} --results-path {results_path} --log-run "
                "--description \"<hypothesis>\"`"
            ),
            "5. If the metric improves materially or simplifies at equal performance, keep the change. Otherwise revert.",
            "6. Regenerate this brief before handing off to the next agent session.",
        ]
    )

    config.brief_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return config.brief_path


def _load_results(path: Path) -> pd.DataFrame:
    frame = load_results_history(path)
    if frame.empty:
        return frame
    for column in ("metric", "avg_total_return_30d"):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def _load_summary(path: Path) -> dict | None:
    return _load_json(path)


def _load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(Path.cwd())).replace("\\", "/")
    except ValueError:
        try:
            return str(path.relative_to(DEFAULT_SHORT_TERM_RESEARCH_ROOT.parent)).replace("\\", "/")
        except ValueError:
            return str(path).replace("\\", "/")
