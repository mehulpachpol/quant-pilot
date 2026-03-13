# Reversal AutoResearch Program

This repository contains a fixed evaluation harness for short-term Indian equity reversal research.

## Objective

Improve a 30-trading-day reversal strategy for Indian equities.

At each entry date:

1. Use only information available up to that date.
2. Screen the eligible universe.
3. Identify stocks that have experienced a meaningful drawdown and are turning up again.
4. Rank the eligible stocks using the strategy score in `strategy.md`.
5. Buy the top `N` stocks with equal weights.
6. `N` cannot be less than `5`.
7. Hold for `X` trading days.
8. The holding period can be changed if the strategy improves, but not below `15` days.
9. Measure realized forward performance.

The research goal is to improve the X-day forward strategy metric over at least `80` historical instances.

## Fixed Files

These files define the evaluation harness and should be treated as read-only during strategy iteration unless the human explicitly asks to change the framework:

- `quantpilot/short_term_features.py`
- `quantpilot/short_term_backtester.py`
- `quantpilot/short_term_strategy.py`
- `quantpilot/short_term_research.py`
- `quantpilot/short_term_autoresearch.py`
- `quantpilot/data_loader.py`

## Editable Files

The intended mutable files for reversal research iterations are:

- `research/short_term/reversal/strategy.md`
- `research/short_term/reversal/research_log.md`
- `quantpilot/short_term_features.py` only if a new derived feature is needed

`research/short_term/reversal/results.json` is append-only. Add new experiment records but do not rewrite prior history.

## Data Assumptions

- Use local data under `data/`.
- Do not look ahead beyond the entry date.
- For prices, treat the signal date as the decision point and start the holding return from the next trading day.
- The universe must respect the market-cap and liquidity filters in `strategy.md`.

## Reversal Strategy Shape

The reversal strategy is defined by:

- universe filters
- entry frequency
- holding window
- portfolio size
- feature filters that capture drawdown and turn-up behavior
- weighted score terms that rank rebound quality

The initial reversal strategy should look for:

- a prior decline or meaningful distance from recent highs
- a recent turn-up from lows
- improving short-term price action
- liquidity / volume confirmation
- risk controls to avoid broken, illiquid, or parabolic junk

## Feature Scope

The short-term engine may use derived columns built from the historical price series, including:

- momentum windows
- moving averages and price versus moving averages
- realized volatility
- rolling highs and lows
- drawdown from recent highs
- rebound from recent lows
- traded value and relative volume
- positive-day ratios

Slow-moving fundamental variables may be added later as filters, but the reversal family is technical-first.

## Evaluation Metric

Primary metric:

- `average_total_return_30d`

Secondary metrics used for stability and tie-breaking:

- `hit_rate`
- `median_total_return_30d`
- `worst_decile_return_30d`
- `average_alpha_30d`
- `chained_max_drawdown`

The harness also computes a composite score that penalizes poor downside and instability, but the primary quantity to improve is the average 30-day equal-weight forward return.

## Minimum Test Coverage

Any strategy comparison should be based on at least `50` historical entry instances.

## Logging

Every evaluation should append one record to `research/short_term/reversal/results.json` with:

- `run_id`
- `timestamp_utc`
- `strategy_name`
- `metric`
- `avg_total_return_30d`
- `hit_rate`
- `median_total_return_30d`
- `worst_decile_return_30d`
- `best_rise_return_30d`
- `avg_alpha_30d`
- `num_vintages`
- `status`
- `description`

Also append a short experiment note to `research/short_term/reversal/research_log.md`.

## Simplicity Rule

If two strategies perform similarly, prefer the simpler one.

Minor gains are not worth making the strategy definition significantly more complex.

## Workflow

1. Read `program.md`.
2. Read `strategy.md`.
3. Read `results.json` and `research_log.md`.
4. Propose one strategy change.
5. Modify `strategy.md`, and add a feature in `quantpilot/short_term_features.py` only if the idea cannot be expressed with the existing feature set.
6. Run the short-term evaluation harness.
7. Log the result.
8. Keep the change only if it improves the research objective or materially simplifies the strategy with no meaningful loss.
