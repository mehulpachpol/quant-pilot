# Strategy Spec

The strategy definition lives in the TOML block below. The short-term engine reads only this block.

```toml
[strategy]
name = "agent_quarterly_quality_v1"
description = "LLM-guided quarterly one-stock breakout strategy using simple long-term trend-quality ranking."
portfolio_size = 1
holding_days = 30
entry_frequency = "Q"
min_vintages = 50

[universe]
min_market_cap_inr = 10000000000.0
min_adv_inr = 50000000.0
adv_feature = "adv_63"

[[filters]]
feature = "price_vs_ma_200"
operator = ">"
value = 0.050000

[[filters]]
feature = "distance_to_126d_high"
operator = ">"
value = -0.080000

[[filters]]
feature = "momentum_20"
operator = ">"
value = 0.050000

[[filters]]
feature = "price_vs_ma_50"
operator = ">"
value = 0.100000

[[filters]]
feature = "relative_volume_20"
operator = ">"
value = 1.100000

[[filters]]
feature = "volume_acceleration_10"
operator = ">"
value = 0.000000

[[filters]]
feature = "momentum_63"
operator = ">"
value = 0.050000

[[score]]
feature = "ma_50_over_ma_200"
transform = "rank"
weight = 0.200000

[[score]]
feature = "price_vs_ma_200"
transform = "rank"
weight = 0.200000
```
