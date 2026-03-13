from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


DEFAULT_SHORT_TERM_RESEARCH_ROOT = Path("research") / "short_term"
SHORT_TERM_STRATEGY_FAMILIES = ("breakout", "reversal")


@dataclass(frozen=True, slots=True)
class ShortTermFamilyPaths:
    family: str
    family_dir: Path
    program_path: Path
    agent_loop_path: Path
    strategy_path: Path
    results_path: Path
    research_log_path: Path
    brief_path: Path
    output_dir: Path


def resolve_short_term_family_paths(
    family: str,
    research_root: Path = DEFAULT_SHORT_TERM_RESEARCH_ROOT,
    strategy_path: Path | None = None,
    results_path: Path | None = None,
    research_log_path: Path | None = None,
    brief_path: Path | None = None,
    output_dir: Path | None = None,
) -> ShortTermFamilyPaths:
    normalized_family = family.strip().lower()
    if normalized_family not in SHORT_TERM_STRATEGY_FAMILIES:
        raise ValueError(
            f"Unsupported short-term strategy family: {family}. "
            f"Expected one of {', '.join(SHORT_TERM_STRATEGY_FAMILIES)}."
        )

    family_dir = research_root / normalized_family
    return ShortTermFamilyPaths(
        family=normalized_family,
        family_dir=family_dir,
        program_path=family_dir / "program.md",
        agent_loop_path=family_dir / "agent_loop.md",
        strategy_path=strategy_path or family_dir / "strategy.md",
        results_path=results_path or family_dir / "results.json",
        research_log_path=research_log_path or family_dir / "research_log.md",
        brief_path=brief_path or family_dir / "agent_brief.md",
        output_dir=output_dir or Path(f"output_short_term_{normalized_family}"),
    )
