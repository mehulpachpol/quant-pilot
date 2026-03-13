# Strategy Spec

The strategy definition lives in the TOML block below. The short-term engine reads only this block.

```toml
[strategy]
name = "short_term_auto_00005"
description = "Autoresearch short-term strategy with 5 filters, 5 score terms, portfolio size 8, and M entries."
portfolio_size = 8
holding_days = 30
entry_frequency = "M"
min_vintages = 50

[universe]
min_market_cap_inr = 20000000000.0
min_adv_inr = 50000000.0
adv_feature = "adv_20"

[[filters]]
feature = "ma_50_over_ma_200"
operator = ">"
value = 0.000000

[[filters]]
feature = "momentum_63"
operator = ">"
value = 0.000000

[[filters]]
feature = "distance_to_126d_high"
operator = ">"
value = -0.080000

[[filters]]
feature = "relative_volume_20"
operator = ">"
value = 0.900000

[[filters]]
feature = "distance_to_126d_high"
operator = ">"
value = -0.050000

[[score]]
feature = "momentum_20"
transform = "rank"
weight = 0.350000

[[score]]
feature = "momentum_63"
transform = "zscore"
weight = 0.250000

[[score]]
feature = "relative_volume_20"
transform = "rank"
weight = 0.050000

[[score]]
feature = "distance_to_126d_high"
transform = "rank"
weight = 0.150000

[[score]]
feature = "volatility_20"
transform = "rank"
weight = -0.050000
```
