# Agent Loop

This file is the handoff contract for coding agents such as Codex or Claude Code.

## Goal

Improve the short-term Indian equity strategy for a 30-trading-day holding window.

The agent is expected to provide the research intelligence:

- read prior experiments
- infer what is working and what is failing
- propose one concrete hypothesis
- edit the strategy and, if needed, add a new derived feature
- run the evaluation
- keep only improvements or simplifications with no meaningful loss
- log the result
- regenerate the handoff brief

## Allowed Edits

- `strategy.md`
- `research_log.md`
- `quantpilot/short_term_features.py` only if a new derived feature is needed
- `README.md` only for stable documentation updates

Do not modify the evaluation harness unless the human explicitly asks for it.

## Required Inputs Each Turn

Before making changes, read:

1. `program.md`
2. `agent_brief.md`
3. `strategy.md`
4. `results.json`
5. `research_log.md`

## Standard Commands

Refresh the brief:

```bash
python -m quantpilot short-term-agent-brief
```

Evaluate the current strategy and log the run:

```bash
python -m quantpilot short-term-run --data-dir data --output-dir output_short_term_agent --results-path results.json --log-run --description "<hypothesis>"
```

## Loop

1. Refresh `agent_brief.md`.
2. Form one explicit hypothesis based on recent experiments.
3. Make the smallest coherent change that tests that hypothesis.
4. Run the evaluation command.
5. If the result improves the metric materially, keep the change.
6. If it does not improve, revert the strategy or feature edit.
7. Append a concise note to `research_log.md`.
8. Refresh `agent_brief.md` again for the next session.

## Examples Of Good Hypotheses

- Long-term trend filters may be too restrictive; test a milder `price_vs_ma_200` threshold.
- Short-term continuation appears stronger than pure breakout distance; increase `momentum_20` emphasis.
- Volume confirmation may help only as a filter, not a score term.
- The current portfolio may be too concentrated; compare size `8` versus `10`.
- Add a new feature only if the existing catalog is not enough to test the idea cleanly.

## Stopping Rule

The agent should not stop because it "ran out of ideas". It should keep iterating until the human stops it.

If a single session is bounded, it should still leave behind:

- an updated `strategy.md` if a better strategy was found
- a logged experiment record in `results.json`
- a refreshed `agent_brief.md`
