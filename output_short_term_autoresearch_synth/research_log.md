
## st30-20260312-182708

- Strategy: `breakout_continuation_v1`
- Description: autoresearch startup baseline
- Metric: `0.002460`
- Avg 30d return: `0.49%`
- Hit rate: `55.13%`
- Median 30d return: `0.23%`
- Worst decile 30d return: `-4.79%`
- Avg alpha 30d: `0.10%`
- Num vintages: `78`
- Status: `keep`
## st30-20260312-182708

- Strategy: `short_term_auto_00001`
- Description: switch transform relative_volume_20 rank->zscore; add filter distance_to_126d_high > -0.05; tweak weight relative_volume_20 0.20->0.05
- Metric: `0.004472`
- Avg 30d return: `0.80%`
- Hit rate: `61.54%`
- Median 30d return: `0.84%`
- Worst decile 30d return: `-4.74%`
- Avg alpha 30d: `0.41%`
- Num vintages: `78`
- Status: `keep`
## st30-20260312-182709

- Strategy: `short_term_auto_00002`
- Description: tweak weight relative_volume_20 0.20->0.05; remove filter relative_volume_20
- Error: `'metric'`
- Status: `crash`
## st30-20260312-182710

- Strategy: `short_term_auto_00003`
- Description: replace score feature momentum_20->price_vs_ma_20; switch transform distance_to_126d_high rank->zscore; adv feature adv_20->adv_63
- Error: `'metric'`
- Status: `crash`