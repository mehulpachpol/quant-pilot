# Strategy Spec

The strategy definition lives in the TOML block below. The short-term engine reads only this block.

```toml
[strategy]
name = "agent_concentrated_extension_v5"
description = "Monthly 6-stock breakout basket with soft extension penalties to keep conviction while avoiding the most stretched names."
portfolio_size = 6
holding_days = 30
entry_frequency = "M"
min_vintages = 80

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
value = -0.100000

[[filters]]
feature = "momentum_20"
operator = ">"
value = 0.000000

[[filters]]
feature = "price_vs_ma_50"
operator = ">"
value = 0.050000

[[score]]
feature = "momentum_63"
transform = "zscore"
weight = 0.250000

[[score]]
feature = "volume_acceleration_10"
transform = "rank"
weight = 0.200000

[[score]]
feature = "ma_50_over_ma_200"
transform = "rank"
weight = 0.100000

[[score]]
feature = "volatility_60"
transform = "rank"
weight = -0.050000

[[score]]
feature = "momentum_252"
transform = "rank"
weight = 0.100000

[[score]]
feature = "price_vs_ma_20"
transform = "rank"
weight = -0.100000

[[score]]
feature = "ma_20_over_ma_50"
transform = "rank"
weight = -0.050000
```
