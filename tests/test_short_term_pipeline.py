from __future__ import annotations

from quantpilot.config import ResearchConfig
from quantpilot.short_term_research import run_short_term_research


STRATEGY_TEXT = """# Test Strategy

```toml
[strategy]
name = "test_breakout_v1"
description = "Synthetic short-term breakout smoke test."
portfolio_size = 10
holding_days = 30
entry_frequency = "M"
min_vintages = 24

[universe]
min_market_cap_inr = 10000000000.0
min_adv_inr = 50000000.0
adv_feature = "adv_20"

[[filters]]
feature = "price_vs_ma_200"
operator = ">"
value = 0.0

[[filters]]
feature = "ma_50_over_ma_200"
operator = ">"
value = 0.0

[[filters]]
feature = "momentum_63"
operator = ">"
value = 0.0

[[score]]
feature = "momentum_20"
transform = "rank"
weight = 0.5

[[score]]
feature = "momentum_63"
transform = "rank"
weight = 0.3

[[score]]
feature = "relative_volume_20"
transform = "rank"
weight = 0.2
```
"""


def test_short_term_research_pipeline_runs(tmp_path):
    strategy_path = tmp_path / "strategy.md"
    strategy_path.write_text(STRATEGY_TEXT, encoding="utf-8")

    config = ResearchConfig()
    config.data.use_synthetic_data = True
    config.data.synthetic_stocks = 60
    config.backtest.start_date = "2016-01-01"
    config.backtest.end_date = "2022-12-31"
    config.backtest.min_forward_vintages = 12

    artifacts = run_short_term_research(
        config=config,
        strategy_path=strategy_path,
        output_dir=tmp_path / "output",
    )

    assert artifacts.result.summary.metric != 0.0
    assert artifacts.result.summary.num_vintages >= 24
    assert not artifacts.result.latest_live_portfolio.empty
    assert (tmp_path / "output" / "short_term_summary.json").exists()
    assert (tmp_path / "output" / "short_term_vintages.csv").exists()
    assert (tmp_path / "output" / "short_term_live_portfolio.csv").exists()
