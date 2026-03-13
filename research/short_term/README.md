# Short-Term Research Families

Short-term strategy research now lives under strategy-family directories:

- `research/short_term/breakout/`
- `research/short_term/reversal/`

Each family keeps its own:

- `program.md`: fixed research charter
- `agent_loop.md`: agent handoff workflow
- `strategy.md`: mutable strategy spec
- `results.json`: append-only experiment history
- `research_log.md`: narrative log
- `agent_brief.md`: generated handoff summary

The CLI can target a family directly:

```bash
python -m quantpilot short-term-run --strategy-family breakout --data-dir data
python -m quantpilot short-term-run --strategy-family reversal --data-dir data
python -m quantpilot short-term-autoresearch --strategy-family reversal --data-dir data
```
