# Strategy Spec

The strategy definition lives in the TOML block below. The short-term engine reads only this block.

```toml
[strategy]
name = "short_term_auto_00005"
description = "Autoresearch short-term strategy with 4 filters, 7 score terms, portfolio size 8, and M entries."
portfolio_size = 8
holding_days = 30
entry_frequency = "M"
min_vintages = 80

[universe]
min_market_cap_inr = 20000000000.0
min_adv_inr = 50000000.0
adv_feature = "adv_63"

[[filters]]
feature = "rebound_from_20d_low"
operator = ">"
value = 0.040000

[[filters]]
feature = "price_vs_ma_20"
operator = ">"
value = 0.000000

[[filters]]
feature = "momentum_5"
operator = ">"
value = 0.040000

[[filters]]
feature = "relative_volume_20"
operator = ">"
value = 0.900000

[[score]]
feature = "rebound_from_20d_low"
transform = "rank"
weight = 0.250000

[[score]]
feature = "momentum_20"
transform = "rank"
weight = 0.200000

[[score]]
feature = "positive_day_ratio_20"
transform = "rank"
weight = 0.150000

[[score]]
feature = "volume_acceleration_10"
transform = "rank"
weight = 0.150000

[[score]]
feature = "drawdown_from_126d_high"
transform = "rank"
weight = 0.100000

[[score]]
feature = "volatility_20"
transform = "rank"
weight = -0.050000

[[score]]
feature = "price_vs_ma_200"
transform = "rank"
weight = 0.050000
```
