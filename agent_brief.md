# Agent Brief

Use this file as the starting context for the next LLM-driven research iteration.

## Objective

Improve the 30-trading-day Indian equity strategy using point-in-time historical data.

Editable files:
- `strategy.md`
- `research_log.md`
- `quantpilot/short_term_features.py` if a new derived feature is required

Do not change the evaluation harness unless explicitly requested.

## Current Strategy

- Name: `agent_quarterly_quality_v1`
- Description: LLM-guided quarterly one-stock breakout strategy using simple long-term trend-quality ranking.
- Portfolio size: `1`
- Holding window: `30` trading days
- Entry frequency: `Q`
- Filters: `7`
- Score terms: `2`

## Current Best Metrics

- Metric: `0.045488`
- Average 30d return: `8.96%`
- Hit rate: `62.75%`
- Historical instances: `51`

## Autoresearch State

- Iterations completed: `152`
- Improvements found: `13`
- State timestamp: `2026-03-12T18:41:30.699614+00:00`

## Top Keep Runs

- `agent_iter_quarterly_momentumblend_v2` metric `0.047057` avg30 `8.83%` desc: iteration 5: quarterly one-stock breakout with added momentum blend and volatility penalty
- `agent_quarterly_quality_v1` metric `0.045488` avg30 `8.96%` desc: switch to quarterly high-conviction entries with simple long-term trend-quality ranking
- `agent_breakout_quality_v2` metric `0.039851` avg30 `8.87%` desc: add volatility contraction and stronger breakout quality filters to concentrated 1-stock strategy
- `agent_concentrated_breakout_v1` metric `0.039451` avg30 `8.78%` desc: concentrate to 1 stock with strong extension above ma_50 and ma_200 plus volume confirmation
- `short_term_auto_00150` metric `0.033735` avg30 `5.14%` desc: replace weak positive_day_ratio term with ma_50_over_ma_200 trend quality score

## Recent Runs

- `st30-20260312-184128` `keep` metric `0.033019` avg30 `5.16%` desc: add score term volatility_60 (rank); portfolio size 10->8; add score term momentum_252 (rank)
- `st30-20260312-184129` `discard` metric `0.027296` avg30 `4.30%` desc: portfolio size 8->12; min mcap 10000000000->20000000000; replace score feature volatility_60->distance_to_63d_high
- `st30-20260312-184130` `discard` metric `0.028124` avg30 `4.61%` desc: replace score feature positive_day_ratio_20->momentum_63; min mcap 10000000000->20000000000
- `st30-20260312-185742` `keep` metric `0.033735` avg30 `5.14%` desc: replace weak positive_day_ratio term with ma_50_over_ma_200 trend quality score
- `st30-20260312-192116` `keep` metric `0.039451` avg30 `8.78%` desc: concentrate to 1 stock with strong extension above ma_50 and ma_200 plus volume confirmation
- `st30-20260312-193339` `keep` metric `0.039851` avg30 `8.87%` desc: add volatility contraction and stronger breakout quality filters to concentrated 1-stock strategy
- `st30-20260312-193410` `keep` metric `0.045488` avg30 `8.96%` desc: switch to quarterly high-conviction entries with simple long-term trend-quality ranking
- `st30-20260312-200034` `discard` metric `0.039451` avg30 `8.78%` desc: iteration 1: monthly concentrated breakout with extension plus volume confirmation
- `st30-20260312-200100` `discard` metric `0.039851` avg30 `8.87%` desc: iteration 2: monthly breakout quality with volatility contraction and stronger trend extension
- `st30-20260312-200127` `discard` metric `0.017489` avg30 `4.57%` desc: iteration 3: weekly one-stock quality breakout using simple trend ranking
- `st30-20260312-200146` `discard` metric `0.020039` avg30 `4.41%` desc: iteration 4: weekly two-stock quality breakout using simple trend ranking
- `st30-20260312-200214` `keep` metric `0.047057` avg30 `8.83%` desc: iteration 5: quarterly one-stock breakout with added momentum blend and volatility penalty

## Available Features

- `adv_20`: 20-day average traded value in INR.
- `adv_63`: 63-day average traded value in INR.
- `distance_to_126d_high`: Percent distance of close from 126-day high.
- `distance_to_63d_high`: Percent distance of close from 63-day high.
- `high_126`: Rolling 126-day high of close.
- `high_63`: Rolling 63-day high of close.
- `ma_20`: 20-day moving average of close.
- `ma_200`: 200-day moving average of close.
- `ma_20_over_ma_50`: Percent spread between ma_20 and ma_50.
- `ma_50`: 50-day moving average of close.
- `ma_50_over_ma_200`: Percent spread between ma_50 and ma_200.
- `momentum_10`: 10-trading-day price return.
- `momentum_120`: 120-trading-day price return.
- `momentum_20`: 20-trading-day price return.
- `momentum_252`: 252-trading-day price return.
- `momentum_5`: 5-trading-day price return.
- `momentum_63`: 63-trading-day price return.
- `momentum_acceleration_20_63`: 20-day momentum minus 63-day momentum.
- `positive_day_ratio_20`: Fraction of positive return days over last 20 sessions.
- `price_vs_ma_20`: Percent distance of close above/below ma_20.
- `price_vs_ma_200`: Percent distance of close above/below ma_200.
- `price_vs_ma_50`: Percent distance of close above/below ma_50.
- `relative_volume_20`: Current volume divided by 20-day average volume.
- `traded_value_ratio_20`: Current traded value versus 20-day average traded value minus 1.
- `volatility_10`: 10-day realized volatility annualized.
- `volatility_20`: 20-day realized volatility annualized.
- `volatility_252`: 252-day realized volatility annualized.
- `volatility_60`: 60-day realized volatility annualized.
- `volatility_ratio_10_60`: 10-day volatility divided by 60-day volatility minus 1.
- `volume_acceleration_10`: Current volume versus 10-day average volume minus 1.

## Recommended Agent Workflow

1. Read `program.md`, `strategy.md`, `results.tsv`, and this brief.
2. Form one explicit hypothesis from recent outcomes.
3. Edit `strategy.md` and only add feature code if the hypothesis requires a new derived column.
4. Run: `python -m quantpilot short-term-run --data-dir data --output-dir output_short_term_agent --log-run --description "<hypothesis>"`
5. If the metric improves materially or simplifies at equal performance, keep the change. Otherwise revert.
6. Regenerate this brief before handing off to the next agent session.
