from __future__ import annotations

from pathlib import Path

from quantpilot.short_term_layout import resolve_short_term_family_paths


def test_resolve_short_term_family_paths_defaults():
    paths = resolve_short_term_family_paths("reversal")

    assert paths.family == "reversal"
    assert paths.family_dir == Path("research") / "short_term" / "reversal"
    assert paths.strategy_path == Path("research") / "short_term" / "reversal" / "strategy.md"
    assert paths.results_path == Path("research") / "short_term" / "reversal" / "results.json"
    assert paths.output_dir == Path("output_short_term_reversal")
