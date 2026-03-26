# QuantPilot

QuantPilot is an autonomous factor-discovery and backtesting system for Indian equities. It searches over stock-ranking expressions, evaluates them on quarterly rebalanced portfolios, penalizes complexity, and exports the best factors plus the final top-10 portfolio.

The system is built for two modes:

- real research using local point-in-time market and fundamentals data for Indian stocks
- a synthetic demo mode that generates a realistic enough dataset to exercise the full loop end to end

It also now includes a short-term research harness for 30-trading-day stock selection with:

- family-specific research charters under `research/short_term/<family>/program.md`
- family-specific agent handoff workflows under `research/short_term/<family>/agent_loop.md`
- mutable strategy specs under `research/short_term/<family>/strategy.md`
- append-only experiment tracking under `research/short_term/<family>/results.json`
- monthly rolling evaluation over at least 50 historical entry instances

It also includes a dataset builder that can fetch a free, reproducible research dataset using:

- official NSE constituent CSVs for the stock universe
- Yahoo Finance via `yfinance` for daily prices, benchmark history, quarterly statements, and shares history

## What It Does

- loads daily prices, volume, market cap, benchmark data, and historical fundamentals
- constructs a point-in-time quarterly feature panel
- generates factor expressions from a grammar
- mutates and combines high-performing factors
- simulates equal-weight top-10 portfolios versus a Nifty 50 benchmark
- scores factors on rolling forward 3-year vintages instead of optimizing only for one chained historical backtest
- exports leaderboard tables, full-sample equity curves, forward-vintage outcomes, and the current recommended portfolio

## Expected Real-Data Schema

Place files under `data/` in CSV or Parquet form.

`prices.*`

- `date`
- `symbol`
- `close`
- `volume`
- `market_cap`

`fundamentals.*`

- `symbol`
- `report_date`
- `available_date`
- `revenue`
- `ebitda`
- `net_income`
- `eps`
- `free_cash_flow`
- `total_debt`
- `equity`
- `total_assets`
- `capex`
- `shares_outstanding`

Optional fundamental columns that improve derived metrics:

- `cash`
- `ebit`
- `invested_capital`

`benchmark.*`

- `date`
- `close`

Optional `universe.*`

- `symbol`

If `universe.*` is omitted, the system uses all stocks that pass the liquidity and market-cap filters.

## Install

```bash
pip install -e .[dev]
```

## Frontend Analytics (Streamlit)

The repo includes a simple Streamlit dashboard for exploring per-ticker fundamentals and prices.

```bash
streamlit run streamlit_app.py
```

## Run With Synthetic Demo Data

```bash
quantpilot run --synthetic --iterations 250 --synthetic-stocks 120
```

This writes artifacts into `output/`.

## Run With Real Data

```bash
quantpilot run --data-dir data --iterations 2500 --top-n 10
```

## Build A Larger Universe (1500 Stocks)

The default dataset builder uses index constituents. To expand to a larger liquid universe, build from the full NSE equity list and keep the top symbols after an ADV + market-cap prefilter:

```bash
quantpilot build-dataset --output-dir data --universe-source nse_equity_list --target-universe-size 1500
```

Useful options:

- `--start-date 2012-01-01`
- `--end-date 2025-12-31`
- `--top-n 10`
- `--forward-horizon-years 3`
- `--min-forward-vintages 8`
- `--elite-size 50`
- `--combine-top-k 5`

## Run The Short-Term Strategy Harness

The short-term workflow now supports multiple strategy families under `research/short_term/`.

Current families:

- `breakout`: continuation / base-breakout style strategies
- `reversal`: turn-up-after-drawdown strategies

The breakout baseline is a continuation setup with:

- `ma_200` trend filter
- `ma_50 > ma_200` confirmation
- recent momentum
- proximity to 126-day highs
- relative-volume confirmation
- a small volatility penalty

Run it on real data:

```bash
quantpilot short-term-run --strategy-family breakout --data-dir data --log-run --description "baseline breakout continuation"
```

Run the reversal baseline on real data:

```bash
quantpilot short-term-run --strategy-family reversal --data-dir data --log-run --description "baseline reversal turn-up"
```

Run it on synthetic data:

```bash
quantpilot short-term-run --strategy-family breakout --synthetic --synthetic-stocks 120 --output-dir output_short_term_synth
```

Run the autonomous mutation loop:

```bash
quantpilot short-term-autoresearch --strategy-family breakout --data-dir data
```

For a bounded validation run:

```bash
quantpilot short-term-autoresearch --strategy-family reversal --data-dir data --max-iterations 20
```

Generate an LLM handoff brief for the next agent session:

```bash
quantpilot short-term-agent-brief --strategy-family breakout
```

Useful options:

- `--strategy-family breakout`
- `--strategy-family reversal`
- `--strategy-path research/short_term/<family>/strategy.md`
- `--start-date 2012-01-01`
- `--end-date 2026-03-12`
- `--results-path research/short_term/<family>/results.json`
- `--research-log-path research/short_term/<family>/research_log.md`
- `--max-iterations 20`
- `--pause-seconds 0.5`

Short-term outputs:

- `output_short_term/short_term_summary.json`
- `output_short_term/short_term_vintages.csv`
- `output_short_term/short_term_live_portfolio.csv`
- `output_short_term/short_term_chained_equity_curve.csv`
- `output_short_term/short_term_benchmark_equity_curve.csv`

Research control files:

- `research/short_term/<family>/program.md`: fixed rules for the AutoResearch loop
- `research/short_term/<family>/agent_loop.md`: cross-agent workflow for Codex / Claude style sessions
- `research/short_term/<family>/strategy.md`: only file the agent should change for strategy logic
- `research/short_term/<family>/results.json`: structured experiment history
- `research/short_term/<family>/research_log.md`: narrative experiment notes
- `research/short_term/<family>/agent_brief.md`: generated state summary for the next agent session

Autoresearch outputs:

- `output_short_term_autoresearch/best_strategy.md`
- `output_short_term_autoresearch/autoresearch_state.json`
- `output_short_term_autoresearch/candidates/`

The autoresearch loop keeps running until interrupted unless `--max-iterations` is set.

## Agent-Native Loop

If you do not want API calls inside the repo, use the built-in commands as an evaluation harness and let an external coding agent drive the reasoning loop. The repo does not invoke Codex or Claude on its own; instead it exposes:

- a stable evaluation command
- append-only experiment history
- a generated `agent_brief.md`
- explicit rules in `program.md` and `agent_loop.md`

That lets a future agent session resume from the current state, form a hypothesis, edit the strategy, run the experiment, and continue the loop intelligently.

## Build a Free Dataset

```bash
quantpilot build-dataset --output-dir data --start-date 2012-01-01
```

Useful options:

- `--end-date 2025-12-31`
- `--max-symbols 100`
- `--price-batch-size 40`
- `--max-workers 4`
- `--fundamental-lag-days 45`

The builder writes:

- `data/prices.parquet`
- `data/fundamentals.parquet`
- `data/benchmark.parquet`
- `data/universe.parquet`
- `data/dataset_manifest.json`

Notes:

- `available_date` for fundamentals is approximated as `report_date + 45 days`, because Yahoo statement tables do not expose a reliable point-in-time filing timestamp.
- The final universe size depends on the current overlap between the official Nifty 500 and Nifty Smallcap 250 constituent lists after deduplication.
- Some Yahoo tickers may have incomplete statements or shares history; those gaps are recorded in `data/dataset_builder_failures.csv`.

## Incrementally Update Missing Daily Data

To append newly available daily prices and benchmark rows into an existing dataset:

```bash
quantpilot update-dataset --data-dir data
```

Useful options:

- `--end-date 2026-03-13`
- `--lookback-buffer-days 7`
- `--price-batch-size 40`

The repository also includes [run_daily_data_update.ps1](/d:/Project-S/QuantPilot/scripts/run_daily_data_update.ps1), which can be scheduled to run nightly after the market close.

## Public Filings Fundamentals (NSE XBRL)

If you need deeper history than `yfinance` provides, you can backfill quarterly and annual financials from NSE public filings (XBRL where available).

This writes:

- `data/nse_quarterly_results.parquet`: quarterly revenue, profit, EPS (and metadata)
- `data/nse_annual_financials.parquet`: annual balance sheet + cashflow derived fields where available

It also merges quarterly `revenue`, `net_income`, and `eps` into `data/fundamentals.parquet` on `(symbol, report_date)`.

Run:

```bash
quantpilot build-public-fundamentals --data-dir data --quarters 50 --annual-years 15 --max-workers 8 --pause-seconds 0.05
```

Notes:

- This is network-heavy. Tune `--max-workers` and `--pause-seconds` if you hit throttling.
- The NSE endpoint used for quarterly results may not include the most recent quarters for all symbols; treat this as a best-effort public archive backfill.

## Outputs

`output/leaderboard.csv`

- ranked factors, reward, core stats, and complexity

`output/top_factor_equity_curve.csv`

- daily equity curve for the best factor

`output/final_portfolio.csv`

- most recent top-10 portfolio and weights

`output/forward_vintages.csv`

- rolling forward-horizon outcomes for the best factor across historical start dates

`output/search_summary.json`

- summary metadata, best factor, full-sample stats, forward-vintage summary, and paths to artifacts

`output/equity_curve.png`

- exported if `matplotlib` is available

## Limits

The repository does not bundle a licensed Indian fundamentals history. To generate a live investment recommendation, supply a proper point-in-time dataset. The synthetic mode is only for smoke-testing the research loop.

The free dataset builder is suitable for experimentation, but it is still a best-effort retail-data pipeline. Yahoo data can be incomplete, and the builder uses a heuristic filing lag for `available_date`. If you want institutional-grade point-in-time research, replace it with a licensed vendor feed.
