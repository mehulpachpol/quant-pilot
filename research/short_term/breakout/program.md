# Short-Term AutoResearch Program

This repository contains a fixed evaluation harness for short-term Indian equity strategy research.

## Objective

Improve the 30-trading-day stock selection strategy for Indian equities.

At each entry date:

1. Use only information available up to that date.
2. Screen the eligible universe.
3. Rank stocks using the strategy score in `strategy.md`.
4. Buy the top `N` stocks with equal weights.
5. In any given case N can not be less than 5
6. Hold for `X` trading days.
7. The holding period can also be changed if the trategy improve but not less than 15 days
8. Measure realized forward performance.

The research goal is to improve the X-day forward strategy metric over at least `80` historical instances.

## Fixed Files

These files define the evaluation harness and should be treated as read-only during strategy iteration unless the human explicitly asks to change the framework:

- `quantpilot/short_term_features.py`
- `quantpilot/short_term_backtester.py`
- `quantpilot/short_term_strategy.py`
- `quantpilot/short_term_research.py`
- `quantpilot/data_loader.py`

## Editable Files

The intended mutable files for research iterations are:

- `strategy.md`
- `research_log.md`
- `quantpilot/short_term_features.py` only if a new derived feature is needed

`results.json` is append-only. Add new experiment records but do not rewrite prior history.

## Data Assumptions

- Use local data under `data/`.
- Do not look ahead beyond the entry date.
- For prices, treat the signal date as the decision point and start the holding return from the next trading day.
- The universe must respect the market-cap and liquidity filters in `strategy.md`.

## Strategy Shape

The strategy is defined by:

- universe filters
- entry frequency
- holding window
- portfolio size
- feature filters
- weighted score terms

The initial strategy is a breakout-continuation setup with volume confirmation and long-term trend filters.

## Feature Scope

The short-term engine may use derived columns built from the historical price series, including:

- momentum windows
- moving averages, including `ma_200`
- price vs moving averages
- realized volatility
- traded value and average traded value
- relative volume
- rolling highs
- distance to highs
- positive-day ratios

Slow-moving fundamental variables may be added later as filters, but v1 is technical-first.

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

Every evaluation should append one record to `results.json` with:

- `run_id`
- `timestamp_utc`
- `strategy_name`
- `metric`
- `avg_total_return_30d`
- `hit_rate`
- `median_total_return_30d`
- `worst_decile_return_30d`
- `avg_alpha_30d`
- `num_vintages`
- `status`
- `description`

Also append a short experiment note to `research_log.md`.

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
9. Add a commit by adding the strategy file to this repository if the strategy has seen improvements based on total adjusted score
