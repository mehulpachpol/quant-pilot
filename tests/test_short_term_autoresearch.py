from __future__ import annotations

from quantpilot.config import ResearchConfig
from quantpilot.short_term_autoresearch import AutoResearchConfig, run_short_term_autoresearch


STRATEGY_TEXT = """# Strategy Spec

```toml
[strategy]
name = "breakout_continuation_v1"
description = "30-day breakout continuation with volume confirmation and long-term trend filter."
portfolio_size = 10
holding_days = 30
entry_frequency = "M"
min_vintages = 50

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

[[filters]]
feature = "distance_to_126d_high"
operator = ">"
value = -0.08

[[filters]]
feature = "relative_volume_20"
operator = ">"
value = 0.9

[[score]]
feature = "momentum_20"
transform = "rank"
weight = 0.35

[[score]]
feature = "momentum_63"
transform = "rank"
weight = 0.25

[[score]]
feature = "relative_volume_20"
transform = "rank"
weight = 0.20

[[score]]
feature = "distance_to_126d_high"
transform = "rank"
weight = 0.15

[[score]]
feature = "volatility_20"
transform = "rank"
weight = -0.05
```
"""


def test_short_term_autoresearch_runs_multiple_iterations(tmp_path):
    strategy_path = tmp_path / "strategy.md"
    strategy_path.write_text(STRATEGY_TEXT, encoding="utf-8")

    results_path = tmp_path / "results.tsv"
    results_path.write_text(
        (
            "run_id\ttimestamp_utc\tstrategy_name\tmetric\tavg_total_return_30d\t"
            "hit_rate\tmedian_total_return_30d\tworst_decile_return_30d\t"
            "avg_alpha_30d\tnum_vintages\tstatus\tdescription\n"
        ),
        encoding="utf-8",
    )
    research_log_path = tmp_path / "research_log.md"
    research_log_path.write_text("# Test Research Log\n", encoding="utf-8")

    config = ResearchConfig()
    config.data.use_synthetic_data = True
    config.data.synthetic_stocks = 70
    config.backtest.start_date = "2016-01-01"
    config.backtest.end_date = "2022-12-31"
    config.backtest.min_forward_vintages = 12

    state = run_short_term_autoresearch(
        research_config=config,
        loop_config=AutoResearchConfig(
            strategy_path=strategy_path,
            results_path=results_path,
            research_log_path=research_log_path,
            output_dir=tmp_path / "output",
            max_iterations=3,
            seed=11,
        ),
    )

    assert state.iterations_completed == 3
    assert state.best_result.summary.num_vintages >= 50
    assert (tmp_path / "output" / "autoresearch_state.json").exists()
    assert (tmp_path / "output" / "best_strategy.md").exists()
    assert any("short_term_auto_" in line for line in results_path.read_text(encoding="utf-8").splitlines())
