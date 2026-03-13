# Research Log

## Baseline

Initialized the short-term 30-trading-day AutoResearch framework with a breakout-continuation baseline:

- `close > ma_200`
- `ma_50 > ma_200`
- positive 63-day momentum
- near 126-day highs
- relative volume confirmation
- volatility penalty

The intended loop is to change only `strategy.md`, evaluate, and append results here.

## st30-20260312-175303

- Strategy: `breakout_continuation_v1`
- Description: baseline breakout continuation with ma_200 filter
- Metric: `0.021190`
- Avg 30d return: `3.41%`
- Hit rate: `69.51%`
- Median 30d return: `3.63%`
- Worst decile 30d return: `-5.74%`
- Avg alpha 30d: `1.78%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183503

- Strategy: `short_term_auto_00001`
- Description: portfolio size 10->12; remove filter relative_volume_20; drop score term momentum_20 (rank)
- Metric: `0.017215`
- Avg 30d return: `2.92%`
- Hit rate: `66.46%`
- Median 30d return: `3.06%`
- Worst decile 30d return: `-6.07%`
- Avg alpha 30d: `1.29%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183504

- Strategy: `short_term_auto_00002`
- Description: adv feature adv_20->adv_63
- Metric: `0.021051`
- Avg 30d return: `3.42%`
- Hit rate: `68.90%`
- Median 30d return: `3.48%`
- Worst decile 30d return: `-5.81%`
- Avg alpha 30d: `1.79%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183505

- Strategy: `short_term_auto_00003`
- Description: remove filter price_vs_ma_200
- Metric: `0.020922`
- Avg 30d return: `3.40%`
- Hit rate: `68.90%`
- Median 30d return: `3.63%`
- Worst decile 30d return: `-5.74%`
- Avg alpha 30d: `1.77%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183506

- Strategy: `short_term_auto_00004`
- Description: replace score feature momentum_63->distance_to_63d_high; drop score term volatility_20 (rank)
- Metric: `0.018255`
- Avg 30d return: `3.04%`
- Hit rate: `67.68%`
- Median 30d return: `2.76%`
- Worst decile 30d return: `-6.16%`
- Avg alpha 30d: `1.41%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183507

- Strategy: `short_term_auto_00005`
- Description: tweak filter momentum_63 0.0->0.1; min mcap 10000000000->20000000000
- Metric: `0.017528`
- Avg 30d return: `2.97%`
- Hit rate: `67.07%`
- Median 30d return: `3.48%`
- Worst decile 30d return: `-6.91%`
- Avg alpha 30d: `1.35%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183508

- Strategy: `short_term_auto_00006`
- Description: min adv 50000000->75000000; portfolio size 10->8
- Metric: `0.018282`
- Avg 30d return: `3.11%`
- Hit rate: `66.46%`
- Median 30d return: `2.91%`
- Worst decile 30d return: `-6.44%`
- Avg alpha 30d: `1.49%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183510

- Strategy: `short_term_auto_00007`
- Description: tweak weight relative_volume_20 0.20->0.05
- Metric: `0.018659`
- Avg 30d return: `3.06%`
- Hit rate: `68.90%`
- Median 30d return: `3.16%`
- Worst decile 30d return: `-6.44%`
- Avg alpha 30d: `1.44%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183513

- Strategy: `short_term_auto_00008`
- Description: switch transform volatility_20 rank->zscore; min mcap 10000000000->20000000000; switch transform relative_volume_20 rank->zscore
- Metric: `0.014466`
- Avg 30d return: `2.55%`
- Hit rate: `64.02%`
- Median 30d return: `1.97%`
- Worst decile 30d return: `-6.36%`
- Avg alpha 30d: `0.93%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183515

- Strategy: `short_term_auto_00009`
- Description: drop score term volatility_20 (rank); tweak weight momentum_20 0.35->0.25
- Metric: `0.021173`
- Avg 30d return: `3.36%`
- Hit rate: `70.73%`
- Median 30d return: `3.22%`
- Worst decile 30d return: `-6.08%`
- Avg alpha 30d: `1.74%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183518

- Strategy: `short_term_auto_00010`
- Description: drop score term relative_volume_20 (rank); replace score feature momentum_63->momentum_5; add filter positive_day_ratio_20 > 0.6
- Metric: `0.017466`
- Avg 30d return: `3.01%`
- Hit rate: `65.16%`
- Median 30d return: `3.54%`
- Worst decile 30d return: `-5.96%`
- Avg alpha 30d: `1.51%`
- Num vintages: `155`
- Status: `discard`
## st30-20260312-183520

- Strategy: `short_term_auto_00011`
- Description: drop score term distance_to_126d_high (rank); portfolio size 10->8
- Metric: `0.021018`
- Avg 30d return: `3.61%`
- Hit rate: `65.85%`
- Median 30d return: `3.54%`
- Worst decile 30d return: `-6.26%`
- Avg alpha 30d: `1.98%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183523

- Strategy: `short_term_auto_00012`
- Description: remove filter distance_to_126d_high; tweak weight distance_to_126d_high 0.15->0.10
- Metric: `0.020357`
- Avg 30d return: `3.27%`
- Hit rate: `69.51%`
- Median 30d return: `3.24%`
- Worst decile 30d return: `-5.62%`
- Avg alpha 30d: `1.65%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183525

- Strategy: `short_term_auto_00013`
- Description: remove filter momentum_63
- Metric: `0.020685`
- Avg 30d return: `3.33%`
- Hit rate: `69.51%`
- Median 30d return: `3.32%`
- Worst decile 30d return: `-5.87%`
- Avg alpha 30d: `1.71%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183528

- Strategy: `short_term_auto_00014`
- Description: replace score feature distance_to_126d_high->price_vs_ma_20; add score term momentum_5 (zscore); replace score feature price_vs_ma_20->momentum_252
- Metric: `0.019297`
- Avg 30d return: `3.33%`
- Hit rate: `65.24%`
- Median 30d return: `2.93%`
- Worst decile 30d return: `-5.86%`
- Avg alpha 30d: `1.71%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183531

- Strategy: `short_term_auto_00015`
- Description: portfolio size 10->8; replace score feature relative_volume_20->volatility_60
- Metric: `0.015967`
- Avg 30d return: `2.79%`
- Hit rate: `64.63%`
- Median 30d return: `3.55%`
- Worst decile 30d return: `-6.07%`
- Avg alpha 30d: `1.16%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183533

- Strategy: `short_term_auto_00016`
- Description: add filter relative_volume_20 > 0.8
- Metric: `0.021173`
- Avg 30d return: `3.36%`
- Hit rate: `70.73%`
- Median 30d return: `3.22%`
- Worst decile 30d return: `-6.08%`
- Avg alpha 30d: `1.74%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183536

- Strategy: `short_term_auto_00017`
- Description: add score term price_vs_ma_50 (rank); replace score feature momentum_63->momentum_5; switch transform price_vs_ma_50 rank->zscore
- Metric: `0.019556`
- Avg 30d return: `3.35%`
- Hit rate: `65.85%`
- Median 30d return: `3.17%`
- Worst decile 30d return: `-6.23%`
- Avg alpha 30d: `1.72%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183539

- Strategy: `short_term_auto_00018`
- Description: adv feature adv_20->adv_63
- Metric: `0.021051`
- Avg 30d return: `3.42%`
- Hit rate: `68.90%`
- Median 30d return: `3.48%`
- Worst decile 30d return: `-5.81%`
- Avg alpha 30d: `1.79%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183542

- Strategy: `short_term_auto_00019`
- Description: replace score feature momentum_63->volatility_10
- Metric: `0.012938`
- Avg 30d return: `2.32%`
- Hit rate: `62.80%`
- Median 30d return: `2.44%`
- Worst decile 30d return: `-6.19%`
- Avg alpha 30d: `0.70%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183544

- Strategy: `short_term_auto_00020`
- Description: add score term volatility_10 (rank); switch transform volatility_10 rank->zscore
- Metric: `0.013015`
- Avg 30d return: `2.21%`
- Hit rate: `66.46%`
- Median 30d return: `2.90%`
- Worst decile 30d return: `-6.25%`
- Avg alpha 30d: `0.59%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183547

- Strategy: `short_term_auto_00021`
- Description: tweak filter ma_50_over_ma_200 0.0->0.02; tweak filter price_vs_ma_200 0.0->0.05; adv feature adv_20->adv_63
- Metric: `0.020551`
- Avg 30d return: `3.33%`
- Hit rate: `69.51%`
- Median 30d return: `3.48%`
- Worst decile 30d return: `-6.44%`
- Avg alpha 30d: `1.71%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183550

- Strategy: `short_term_auto_00022`
- Description: replace score feature distance_to_126d_high->volatility_60; add filter distance_to_63d_high > -0.08
- Metric: `0.017873`
- Avg 30d return: `3.06%`
- Hit rate: `65.24%`
- Median 30d return: `2.84%`
- Worst decile 30d return: `-5.33%`
- Avg alpha 30d: `1.43%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183553

- Strategy: `short_term_auto_00023`
- Description: min adv 50000000->75000000; drop score term relative_volume_20 (rank)
- Metric: `0.017001`
- Avg 30d return: `3.00%`
- Hit rate: `64.63%`
- Median 30d return: `3.00%`
- Worst decile 30d return: `-7.04%`
- Avg alpha 30d: `1.37%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183553

- Strategy: `short_term_auto_00024`
- Description: tweak filter momentum_63 0.0->0.15
- Metric: `0.019381`
- Avg 30d return: `3.10%`
- Hit rate: `71.95%`
- Median 30d return: `3.44%`
- Worst decile 30d return: `-7.91%`
- Avg alpha 30d: `1.48%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183554

- Strategy: `short_term_auto_00025`
- Description: switch transform distance_to_126d_high rank->zscore; tweak weight momentum_20 0.25->0.35
- Metric: `0.019557`
- Avg 30d return: `3.13%`
- Hit rate: `70.73%`
- Median 30d return: `3.02%`
- Worst decile 30d return: `-6.58%`
- Avg alpha 30d: `1.51%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183555

- Strategy: `short_term_auto_00026`
- Description: adv feature adv_20->adv_63; switch transform distance_to_126d_high rank->zscore
- Metric: `0.018547`
- Avg 30d return: `3.01%`
- Hit rate: `69.51%`
- Median 30d return: `3.02%`
- Worst decile 30d return: `-6.30%`
- Avg alpha 30d: `1.39%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183556

- Strategy: `short_term_auto_00027`
- Description: switch transform momentum_20 rank->zscore; tweak filter momentum_63 0.0->0.15; add filter momentum_63 > 0.0
- Metric: `0.020680`
- Avg 30d return: `3.36%`
- Hit rate: `70.73%`
- Median 30d return: `3.36%`
- Worst decile 30d return: `-7.91%`
- Avg alpha 30d: `1.74%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183559

- Strategy: `short_term_auto_00028`
- Description: add filter positive_day_ratio_20 > 0.65
- Metric: `0.016504`
- Avg 30d return: `2.92%`
- Hit rate: `65.44%`
- Median 30d return: `2.72%`
- Worst decile 30d return: `-6.97%`
- Avg alpha 30d: `1.46%`
- Num vintages: `136`
- Status: `discard`
## st30-20260312-183602

- Strategy: `short_term_auto_00029`
- Description: tweak filter distance_to_126d_high -0.08->-0.03; min mcap 10000000000->15000000000
- Metric: `0.015592`
- Avg 30d return: `2.68%`
- Hit rate: `66.46%`
- Median 30d return: `2.79%`
- Worst decile 30d return: `-6.81%`
- Avg alpha 30d: `1.06%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183605

- Strategy: `short_term_auto_00030`
- Description: tweak weight relative_volume_20 0.20->0.30
- Metric: `0.019394`
- Avg 30d return: `3.19%`
- Hit rate: `68.29%`
- Median 30d return: `3.04%`
- Worst decile 30d return: `-6.04%`
- Avg alpha 30d: `1.56%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183608

- Strategy: `short_term_auto_00031`
- Description: add score term ma_50_over_ma_200 (zscore); portfolio size 10->12
- Metric: `0.020933`
- Avg 30d return: `3.46%`
- Hit rate: `68.29%`
- Median 30d return: `3.23%`
- Worst decile 30d return: `-6.54%`
- Avg alpha 30d: `1.84%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183611

- Strategy: `short_term_auto_00032`
- Description: add filter relative_volume_20 > 1.0; remove filter relative_volume_20; tweak filter price_vs_ma_200 0.0->0.05
- Metric: `0.021303`
- Avg 30d return: `3.35%`
- Hit rate: `71.34%`
- Median 30d return: `3.05%`
- Worst decile 30d return: `-6.06%`
- Avg alpha 30d: `1.73%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183614

- Strategy: `short_term_auto_00033`
- Description: add score term volatility_20 (rank)
- Metric: `0.018916`
- Avg 30d return: `3.07%`
- Hit rate: `69.51%`
- Median 30d return: `3.00%`
- Worst decile 30d return: `-6.33%`
- Avg alpha 30d: `1.44%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183616

- Strategy: `short_term_auto_00034`
- Description: replace score feature momentum_63->volatility_60; portfolio size 10->12
- Metric: `0.011793`
- Avg 30d return: `2.01%`
- Hit rate: `65.85%`
- Median 30d return: `2.09%`
- Worst decile 30d return: `-6.19%`
- Avg alpha 30d: `0.39%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183619

- Strategy: `short_term_auto_00035`
- Description: drop score term momentum_20 (rank)
- Metric: `0.017859`
- Avg 30d return: `3.07%`
- Hit rate: `65.24%`
- Median 30d return: `2.92%`
- Worst decile 30d return: `-5.61%`
- Avg alpha 30d: `1.45%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183622

- Strategy: `short_term_auto_00036`
- Description: drop score term distance_to_126d_high (rank); add score term price_vs_ma_20 (zscore); tweak filter relative_volume_20 0.9->1.1
- Metric: `0.017843`
- Avg 30d return: `3.03%`
- Hit rate: `66.46%`
- Median 30d return: `2.36%`
- Worst decile 30d return: `-6.11%`
- Avg alpha 30d: `1.40%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183624

- Strategy: `short_term_auto_00037`
- Description: tweak filter relative_volume_20 0.9->1.0; min mcap 10000000000->15000000000
- Metric: `0.017349`
- Avg 30d return: `2.93%`
- Hit rate: `66.46%`
- Median 30d return: `2.96%`
- Worst decile 30d return: `-5.95%`
- Avg alpha 30d: `1.31%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183627

- Strategy: `short_term_auto_00038`
- Description: tweak weight momentum_20 0.35->0.25; switch transform momentum_20 rank->zscore
- Metric: `0.020969`
- Avg 30d return: `3.41%`
- Hit rate: `69.51%`
- Median 30d return: `3.09%`
- Worst decile 30d return: `-6.45%`
- Avg alpha 30d: `1.78%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183630

- Strategy: `short_term_auto_00039`
- Description: remove filter ma_50_over_ma_200; remove filter relative_volume_20
- Metric: `0.022298`
- Avg 30d return: `3.61%`
- Hit rate: `70.12%`
- Median 30d return: `4.13%`
- Worst decile 30d return: `-6.78%`
- Avg alpha 30d: `1.98%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183633

- Strategy: `short_term_auto_00040`
- Description: no-op mutation fallback
- Metric: `0.022298`
- Avg 30d return: `3.61%`
- Hit rate: `70.12%`
- Median 30d return: `4.13%`
- Worst decile 30d return: `-6.78%`
- Avg alpha 30d: `1.98%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183635

- Strategy: `short_term_auto_00041`
- Description: adv feature adv_20->adv_63; replace score feature distance_to_126d_high->volume_acceleration_10
- Metric: `0.024284`
- Avg 30d return: `3.82%`
- Hit rate: `70.73%`
- Median 30d return: `3.36%`
- Worst decile 30d return: `-5.16%`
- Avg alpha 30d: `2.20%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183638

- Strategy: `short_term_auto_00042`
- Description: switch transform momentum_63 rank->zscore
- Metric: `0.027791`
- Avg 30d return: `4.27%`
- Hit rate: `74.39%`
- Median 30d return: `4.36%`
- Worst decile 30d return: `-7.13%`
- Avg alpha 30d: `2.64%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183641

- Strategy: `short_term_auto_00043`
- Description: portfolio size 10->12; add score term distance_to_63d_high (zscore); min adv 50000000->75000000
- Metric: `0.016400`
- Avg 30d return: `2.74%`
- Hit rate: `67.68%`
- Median 30d return: `2.86%`
- Worst decile 30d return: `-6.56%`
- Avg alpha 30d: `1.12%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183644

- Strategy: `short_term_auto_00044`
- Description: replace score feature momentum_63->momentum_20; min mcap 10000000000->15000000000
- Metric: `0.024410`
- Avg 30d return: `4.05%`
- Hit rate: `68.29%`
- Median 30d return: `3.53%`
- Worst decile 30d return: `-6.29%`
- Avg alpha 30d: `2.43%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183646

- Strategy: `short_term_auto_00045`
- Description: add filter price_vs_ma_50 > 0.02; add score term distance_to_126d_high (rank)
- Metric: `0.027329`
- Avg 30d return: `4.21%`
- Hit rate: `74.39%`
- Median 30d return: `4.19%`
- Worst decile 30d return: `-7.75%`
- Avg alpha 30d: `2.59%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183649

- Strategy: `short_term_auto_00046`
- Description: no-op mutation fallback
- Metric: `0.027791`
- Avg 30d return: `4.27%`
- Hit rate: `74.39%`
- Median 30d return: `4.36%`
- Worst decile 30d return: `-7.13%`
- Avg alpha 30d: `2.64%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183652

- Strategy: `short_term_auto_00047`
- Description: remove filter relative_volume_20; add score term volatility_20 (zscore); add filter positive_day_ratio_20 > 0.55
- Metric: `0.016024`
- Avg 30d return: `2.57%`
- Hit rate: `69.51%`
- Median 30d return: `2.66%`
- Worst decile 30d return: `-5.32%`
- Avg alpha 30d: `0.94%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183655

- Strategy: `short_term_auto_00048`
- Description: tweak filter relative_volume_20 0.9->1.1; drop score term momentum_20 (rank); add score term momentum_5 (zscore)
- Metric: `0.017859`
- Avg 30d return: `3.08%`
- Hit rate: `65.24%`
- Median 30d return: `2.90%`
- Worst decile 30d return: `-6.01%`
- Avg alpha 30d: `1.46%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183657

- Strategy: `short_term_auto_00049`
- Description: no-op mutation fallback
- Metric: `0.027791`
- Avg 30d return: `4.27%`
- Hit rate: `74.39%`
- Median 30d return: `4.36%`
- Worst decile 30d return: `-7.13%`
- Avg alpha 30d: `2.64%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183700

- Strategy: `short_term_auto_00050`
- Description: min adv 50000000->75000000
- Metric: `0.025023`
- Avg 30d return: `3.93%`
- Hit rate: `73.17%`
- Median 30d return: `4.10%`
- Worst decile 30d return: `-7.38%`
- Avg alpha 30d: `2.30%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183703

- Strategy: `short_term_auto_00051`
- Description: add score term momentum_63 (rank)
- Metric: `0.027378`
- Avg 30d return: `4.24%`
- Hit rate: `73.78%`
- Median 30d return: `4.53%`
- Worst decile 30d return: `-7.14%`
- Avg alpha 30d: `2.62%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183706

- Strategy: `short_term_auto_00052`
- Description: switch transform momentum_63 zscore->rank; tweak filter distance_to_126d_high -0.08->-0.03; tweak filter momentum_63 0.0->0.15
- Metric: `0.021838`
- Avg 30d return: `3.53%`
- Hit rate: `71.34%`
- Median 30d return: `3.47%`
- Worst decile 30d return: `-7.90%`
- Avg alpha 30d: `1.90%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183708

- Strategy: `short_term_auto_00053`
- Description: add filter momentum_20 > 0.0
- Metric: `0.028127`
- Avg 30d return: `4.32%`
- Hit rate: `74.39%`
- Median 30d return: `4.16%`
- Worst decile 30d return: `-7.33%`
- Avg alpha 30d: `2.69%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183711

- Strategy: `short_term_auto_00054`
- Description: replace score feature momentum_20->momentum_252
- Metric: `0.026696`
- Avg 30d return: `4.28%`
- Hit rate: `71.34%`
- Median 30d return: `4.11%`
- Worst decile 30d return: `-7.46%`
- Avg alpha 30d: `2.66%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183714

- Strategy: `short_term_auto_00055`
- Description: min mcap 10000000000->15000000000; tweak weight relative_volume_20 0.20->0.15; portfolio size 10->8
- Metric: `0.019574`
- Avg 30d return: `3.26%`
- Hit rate: `67.68%`
- Median 30d return: `3.11%`
- Worst decile 30d return: `-6.19%`
- Avg alpha 30d: `1.64%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183717

- Strategy: `short_term_auto_00056`
- Description: add filter price_vs_ma_50 > 0.05
- Metric: `0.028913`
- Avg 30d return: `4.39%`
- Hit rate: `75.00%`
- Median 30d return: `3.77%`
- Worst decile 30d return: `-7.20%`
- Avg alpha 30d: `2.77%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183720

- Strategy: `short_term_auto_00057`
- Description: add filter positive_day_ratio_20 > 0.65; switch transform volume_acceleration_10 rank->zscore; replace score feature momentum_20->ma_50_over_ma_200
- Metric: `0.022014`
- Avg 30d return: `3.81%`
- Hit rate: `66.44%`
- Median 30d return: `3.47%`
- Worst decile 30d return: `-7.37%`
- Avg alpha 30d: `2.28%`
- Num vintages: `149`
- Status: `discard`
## st30-20260312-183723

- Strategy: `short_term_auto_00058`
- Description: switch transform momentum_20 rank->zscore; tweak filter momentum_63 0.0->0.1; add filter momentum_20 > 0.03
- Metric: `0.020386`
- Avg 30d return: `3.34%`
- Hit rate: `69.57%`
- Median 30d return: `3.39%`
- Worst decile 30d return: `-7.06%`
- Avg alpha 30d: `1.79%`
- Num vintages: `161`
- Status: `discard`
## st30-20260312-183726

- Strategy: `short_term_auto_00059`
- Description: switch transform volume_acceleration_10 rank->zscore; tweak weight volume_acceleration_10 0.15->0.30
- Metric: `0.026366`
- Avg 30d return: `4.21%`
- Hit rate: `70.73%`
- Median 30d return: `3.82%`
- Worst decile 30d return: `-6.71%`
- Avg alpha 30d: `2.58%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183729

- Strategy: `short_term_auto_00060`
- Description: replace score feature momentum_63->momentum_10; remove filter ma_50_over_ma_200; portfolio size 10->8
- Metric: `0.021062`
- Avg 30d return: `3.51%`
- Hit rate: `68.29%`
- Median 30d return: `3.03%`
- Worst decile 30d return: `-6.72%`
- Avg alpha 30d: `1.88%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183732

- Strategy: `short_term_auto_00061`
- Description: replace score feature momentum_20->positive_day_ratio_20; add filter distance_to_126d_high > -0.1; drop score term positive_day_ratio_20 (rank)
- Metric: `0.030940`
- Avg 30d return: `4.61%`
- Hit rate: `76.22%`
- Median 30d return: `3.66%`
- Worst decile 30d return: `-6.84%`
- Avg alpha 30d: `2.98%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183735

- Strategy: `short_term_auto_00062`
- Description: portfolio size 10->8; add score term momentum_252 (rank)
- Metric: `0.021888`
- Avg 30d return: `3.59%`
- Hit rate: `68.90%`
- Median 30d return: `3.40%`
- Worst decile 30d return: `-6.54%`
- Avg alpha 30d: `1.97%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183738

- Strategy: `short_term_auto_00063`
- Description: tweak filter price_vs_ma_200 0.0->0.05; replace score feature volatility_20->momentum_20
- Metric: `0.031114`
- Avg 30d return: `4.67%`
- Hit rate: `75.61%`
- Median 30d return: `3.95%`
- Worst decile 30d return: `-6.84%`
- Avg alpha 30d: `3.04%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183741

- Strategy: `short_term_auto_00064`
- Description: portfolio size 10->12; replace score feature relative_volume_20->volume_acceleration_10
- Metric: `0.028581`
- Avg 30d return: `4.40%`
- Hit rate: `73.78%`
- Median 30d return: `4.55%`
- Worst decile 30d return: `-6.77%`
- Avg alpha 30d: `2.77%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183743

- Strategy: `short_term_auto_00065`
- Description: remove filter momentum_63; drop score term relative_volume_20 (rank)
- Metric: `0.032324`
- Avg 30d return: `4.78%`
- Hit rate: `76.83%`
- Median 30d return: `4.27%`
- Worst decile 30d return: `-7.09%`
- Avg alpha 30d: `3.16%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183746

- Strategy: `short_term_auto_00066`
- Description: tweak weight volume_acceleration_10 0.15->0.25; remove filter momentum_20
- Metric: `0.030905`
- Avg 30d return: `4.75%`
- Hit rate: `75.00%`
- Median 30d return: `4.35%`
- Worst decile 30d return: `-8.29%`
- Avg alpha 30d: `3.12%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183749

- Strategy: `short_term_auto_00067`
- Description: tweak weight momentum_63 0.25->0.35
- Metric: `0.032309`
- Avg 30d return: `4.85%`
- Hit rate: `75.61%`
- Median 30d return: `4.35%`
- Worst decile 30d return: `-7.09%`
- Avg alpha 30d: `3.23%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183751

- Strategy: `short_term_auto_00068`
- Description: add score term volatility_10 (rank); add filter price_vs_ma_50 > 0.0
- Metric: `0.031155`
- Avg 30d return: `4.64%`
- Hit rate: `76.22%`
- Median 30d return: `4.28%`
- Worst decile 30d return: `-7.14%`
- Avg alpha 30d: `3.02%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183754

- Strategy: `short_term_auto_00069`
- Description: drop score term volatility_20 (rank); replace score feature distance_to_126d_high->ma_50_over_ma_200; switch transform relative_volume_20 rank->zscore
- Metric: `0.017442`
- Avg 30d return: `3.03%`
- Hit rate: `65.24%`
- Median 30d return: `2.73%`
- Worst decile 30d return: `-6.62%`
- Avg alpha 30d: `1.41%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183757

- Strategy: `short_term_auto_00070`
- Description: switch transform momentum_63 zscore->rank
- Metric: `0.025503`
- Avg 30d return: `4.04%`
- Hit rate: `71.34%`
- Median 30d return: `3.51%`
- Worst decile 30d return: `-6.06%`
- Avg alpha 30d: `2.41%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183800

- Strategy: `short_term_auto_00071`
- Description: replace score feature momentum_20->positive_day_ratio_20; tweak weight volume_acceleration_10 0.15->0.25; tweak weight positive_day_ratio_20 -0.05->-0.05
- Metric: `0.032646`
- Avg 30d return: `4.94%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.07%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183802

- Strategy: `short_term_auto_00072`
- Description: replace score feature volume_acceleration_10->distance_to_126d_high; tweak weight momentum_63 0.25->0.30; min mcap 10000000000->20000000000
- Metric: `0.027205`
- Avg 30d return: `4.24%`
- Hit rate: `72.56%`
- Median 30d return: `4.22%`
- Worst decile 30d return: `-6.39%`
- Avg alpha 30d: `2.62%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183805

- Strategy: `short_term_auto_00073`
- Description: remove filter momentum_20
- Metric: `0.032088`
- Avg 30d return: `4.84%`
- Hit rate: `76.22%`
- Median 30d return: `4.35%`
- Worst decile 30d return: `-8.03%`
- Avg alpha 30d: `3.21%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183807

- Strategy: `short_term_auto_00074`
- Description: portfolio size 10->12; add score term volatility_20 (rank)
- Metric: `0.028178`
- Avg 30d return: `4.33%`
- Hit rate: `74.39%`
- Median 30d return: `4.36%`
- Worst decile 30d return: `-7.63%`
- Avg alpha 30d: `2.71%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183810

- Strategy: `short_term_auto_00075`
- Description: add filter ma_50_over_ma_200 > 0.0; remove filter momentum_20
- Metric: `0.030518`
- Avg 30d return: `4.66%`
- Hit rate: `75.00%`
- Median 30d return: `5.08%`
- Worst decile 30d return: `-7.82%`
- Avg alpha 30d: `3.04%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183813

- Strategy: `short_term_auto_00076`
- Description: remove filter relative_volume_20; tweak weight distance_to_126d_high 0.15->0.20; replace score feature momentum_63->price_vs_ma_200
- Metric: `0.022648`
- Avg 30d return: `3.52%`
- Hit rate: `72.56%`
- Median 30d return: `3.64%`
- Worst decile 30d return: `-6.22%`
- Avg alpha 30d: `1.90%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183815

- Strategy: `short_term_auto_00077`
- Description: remove filter momentum_20; remove filter distance_to_126d_high
- Metric: `0.030959`
- Avg 30d return: `4.78%`
- Hit rate: `74.39%`
- Median 30d return: `4.65%`
- Worst decile 30d return: `-8.03%`
- Avg alpha 30d: `3.16%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183818

- Strategy: `short_term_auto_00078`
- Description: replace score feature volume_acceleration_10->traded_value_ratio_20
- Metric: `0.031876`
- Avg 30d return: `4.80%`
- Hit rate: `75.61%`
- Median 30d return: `4.30%`
- Worst decile 30d return: `-7.09%`
- Avg alpha 30d: `3.17%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183821

- Strategy: `short_term_auto_00079`
- Description: portfolio size 10->8; tweak filter price_vs_ma_200 0.05->0.0
- Metric: `0.031793`
- Avg 30d return: `4.94%`
- Hit rate: `74.39%`
- Median 30d return: `4.90%`
- Worst decile 30d return: `-8.36%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183823

- Strategy: `short_term_auto_00080`
- Description: remove filter price_vs_ma_50
- Metric: `0.031185`
- Avg 30d return: `4.71%`
- Hit rate: `75.61%`
- Median 30d return: `4.51%`
- Worst decile 30d return: `-7.36%`
- Avg alpha 30d: `3.09%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183826

- Strategy: `short_term_auto_00081`
- Description: drop score term volatility_20 (rank); replace score feature momentum_63->ma_50_over_ma_200
- Metric: `0.016966`
- Avg 30d return: `2.91%`
- Hit rate: `65.85%`
- Median 30d return: `2.74%`
- Worst decile 30d return: `-6.33%`
- Avg alpha 30d: `1.29%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183829

- Strategy: `short_term_auto_00082`
- Description: min mcap 10000000000->15000000000
- Metric: `0.029352`
- Avg 30d return: `4.59%`
- Hit rate: `73.17%`
- Median 30d return: `4.29%`
- Worst decile 30d return: `-7.36%`
- Avg alpha 30d: `2.96%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183831

- Strategy: `short_term_auto_00083`
- Description: min mcap 10000000000->15000000000
- Metric: `0.029352`
- Avg 30d return: `4.59%`
- Hit rate: `73.17%`
- Median 30d return: `4.29%`
- Worst decile 30d return: `-7.36%`
- Avg alpha 30d: `2.96%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183834

- Strategy: `short_term_auto_00084`
- Description: switch transform momentum_63 zscore->rank; add filter volatility_20 < 0.65; add score term momentum_20 (rank)
- Metric: `0.023202`
- Avg 30d return: `3.63%`
- Hit rate: `71.17%`
- Median 30d return: `3.50%`
- Worst decile 30d return: `-5.06%`
- Avg alpha 30d: `2.02%`
- Num vintages: `163`
- Status: `discard`
## st30-20260312-183837

- Strategy: `short_term_auto_00085`
- Description: min adv 50000000->100000000
- Metric: `0.025556`
- Avg 30d return: `4.16%`
- Hit rate: `71.34%`
- Median 30d return: `4.10%`
- Worst decile 30d return: `-8.54%`
- Avg alpha 30d: `2.53%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183839

- Strategy: `short_term_auto_00086`
- Description: switch transform positive_day_ratio_20 rank->zscore; remove filter distance_to_126d_high; portfolio size 10->12
- Metric: `0.031043`
- Avg 30d return: `4.68%`
- Hit rate: `75.00%`
- Median 30d return: `4.88%`
- Worst decile 30d return: `-6.64%`
- Avg alpha 30d: `3.05%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183842

- Strategy: `short_term_auto_00087`
- Description: switch transform momentum_63 zscore->rank
- Metric: `0.023956`
- Avg 30d return: `3.85%`
- Hit rate: `68.90%`
- Median 30d return: `3.45%`
- Worst decile 30d return: `-4.17%`
- Avg alpha 30d: `2.22%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183845

- Strategy: `short_term_auto_00088`
- Description: replace score feature momentum_63->positive_day_ratio_20
- Metric: `0.021324`
- Avg 30d return: `3.31%`
- Hit rate: `71.34%`
- Median 30d return: `3.03%`
- Worst decile 30d return: `-5.20%`
- Avg alpha 30d: `1.69%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183847

- Strategy: `short_term_auto_00089`
- Description: remove filter price_vs_ma_200; min mcap 10000000000->15000000000; portfolio size 10->8
- Metric: `0.030713`
- Avg 30d return: `4.85%`
- Hit rate: `73.33%`
- Median 30d return: `4.87%`
- Worst decile 30d return: `-8.33%`
- Avg alpha 30d: `3.25%`
- Num vintages: `165`
- Status: `discard`
## st30-20260312-183850

- Strategy: `short_term_auto_00090`
- Description: tweak weight volume_acceleration_10 0.25->0.35; tweak filter price_vs_ma_200 0.05->0.0
- Metric: `0.030713`
- Avg 30d return: `4.61%`
- Hit rate: `75.61%`
- Median 30d return: `4.43%`
- Worst decile 30d return: `-6.83%`
- Avg alpha 30d: `2.98%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183852

- Strategy: `short_term_auto_00091`
- Description: portfolio size 10->8
- Metric: `0.030880`
- Avg 30d return: `4.83%`
- Hit rate: `74.39%`
- Median 30d return: `4.91%`
- Worst decile 30d return: `-9.08%`
- Avg alpha 30d: `3.21%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183854

- Strategy: `short_term_auto_00092`
- Description: portfolio size 10->12; switch transform positive_day_ratio_20 rank->zscore
- Metric: `0.030190`
- Avg 30d return: `4.54%`
- Hit rate: `75.61%`
- Median 30d return: `4.87%`
- Worst decile 30d return: `-7.06%`
- Avg alpha 30d: `2.91%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183857

- Strategy: `short_term_auto_00093`
- Description: portfolio size 10->8
- Metric: `0.030880`
- Avg 30d return: `4.83%`
- Hit rate: `74.39%`
- Median 30d return: `4.91%`
- Worst decile 30d return: `-9.08%`
- Avg alpha 30d: `3.21%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183900

- Strategy: `short_term_auto_00094`
- Description: portfolio size 10->12; remove filter price_vs_ma_50
- Metric: `0.028281`
- Avg 30d return: `4.39%`
- Hit rate: `73.78%`
- Median 30d return: `4.61%`
- Worst decile 30d return: `-7.75%`
- Avg alpha 30d: `2.77%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183902

- Strategy: `short_term_auto_00095`
- Description: replace score feature positive_day_ratio_20->ma_50_over_ma_200; add score term volatility_10 (zscore); add score term momentum_120 (zscore)
- Metric: `0.029213`
- Avg 30d return: `4.45%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.49%`
- Avg alpha 30d: `2.82%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183905

- Strategy: `short_term_auto_00096`
- Description: min mcap 10000000000->20000000000
- Metric: `0.027469`
- Avg 30d return: `4.33%`
- Hit rate: `72.56%`
- Median 30d return: `4.19%`
- Worst decile 30d return: `-7.22%`
- Avg alpha 30d: `2.70%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183908

- Strategy: `short_term_auto_00097`
- Description: portfolio size 10->8
- Metric: `0.019448`
- Avg 30d return: `3.21%`
- Hit rate: `68.29%`
- Median 30d return: `3.06%`
- Worst decile 30d return: `-6.24%`
- Avg alpha 30d: `1.59%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183911

- Strategy: `short_term_auto_00098`
- Description: switch transform volume_acceleration_10 rank->zscore; min mcap 10000000000->15000000000
- Metric: `0.026798`
- Avg 30d return: `4.11%`
- Hit rate: `73.17%`
- Median 30d return: `3.99%`
- Worst decile 30d return: `-6.12%`
- Avg alpha 30d: `2.49%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183913

- Strategy: `short_term_auto_00099`
- Description: tweak filter distance_to_126d_high -0.1->-0.08; tweak filter distance_to_126d_high -0.08->-0.03
- Metric: `0.021584`
- Avg 30d return: `3.46%`
- Hit rate: `72.56%`
- Median 30d return: `3.63%`
- Worst decile 30d return: `-8.55%`
- Avg alpha 30d: `1.83%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183916

- Strategy: `short_term_auto_00100`
- Description: add score term distance_to_126d_high (zscore); portfolio size 10->12
- Metric: `0.017358`
- Avg 30d return: `2.90%`
- Hit rate: `67.68%`
- Median 30d return: `3.00%`
- Worst decile 30d return: `-6.72%`
- Avg alpha 30d: `1.28%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183919

- Strategy: `short_term_auto_00101`
- Description: portfolio size 10->12; add filter volatility_20 < 0.65
- Metric: `0.025413`
- Avg 30d return: `3.99%`
- Hit rate: `73.01%`
- Median 30d return: `4.30%`
- Worst decile 30d return: `-7.76%`
- Avg alpha 30d: `2.37%`
- Num vintages: `163`
- Status: `discard`
## st30-20260312-183922

- Strategy: `short_term_auto_00102`
- Description: replace score feature momentum_63->momentum_10; remove filter price_vs_ma_50; add score term volume_acceleration_10 (zscore)
- Metric: `0.020065`
- Avg 30d return: `3.38%`
- Hit rate: `66.46%`
- Median 30d return: `3.15%`
- Worst decile 30d return: `-5.61%`
- Avg alpha 30d: `1.76%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183924

- Strategy: `short_term_auto_00103`
- Description: replace score feature positive_day_ratio_20->volatility_20; tweak filter price_vs_ma_200 0.05->0.0; tweak filter distance_to_126d_high -0.08->-0.1
- Metric: `0.029212`
- Avg 30d return: `4.66%`
- Hit rate: `71.34%`
- Median 30d return: `4.48%`
- Worst decile 30d return: `-7.18%`
- Avg alpha 30d: `3.04%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183927

- Strategy: `short_term_auto_00104`
- Description: tweak filter momentum_63 0.0->0.15; add score term momentum_252 (zscore)
- Metric: `0.019097`
- Avg 30d return: `3.17%`
- Hit rate: `69.51%`
- Median 30d return: `3.47%`
- Worst decile 30d return: `-7.82%`
- Avg alpha 30d: `1.54%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183930

- Strategy: `short_term_auto_00105`
- Description: portfolio size 10->12; portfolio size 12->10
- Metric: `0.032646`
- Avg 30d return: `4.94%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.07%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-183933

- Strategy: `short_term_auto_00106`
- Description: tweak weight positive_day_ratio_20 -0.05->-0.15; portfolio size 10->12
- Metric: `0.031329`
- Avg 30d return: `4.63%`
- Hit rate: `76.83%`
- Median 30d return: `5.16%`
- Worst decile 30d return: `-7.06%`
- Avg alpha 30d: `3.01%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183935

- Strategy: `short_term_auto_00107`
- Description: switch transform momentum_63 zscore->rank; tweak weight volume_acceleration_10 0.25->0.30
- Metric: `0.023928`
- Avg 30d return: `3.85%`
- Hit rate: `68.90%`
- Median 30d return: `3.51%`
- Worst decile 30d return: `-4.12%`
- Avg alpha 30d: `2.23%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183938

- Strategy: `short_term_auto_00108`
- Description: remove filter price_vs_ma_50; remove filter price_vs_ma_200; add filter volatility_20 < 0.55
- Metric: `0.022845`
- Avg 30d return: `3.77%`
- Hit rate: `69.51%`
- Median 30d return: `3.98%`
- Worst decile 30d return: `-7.65%`
- Avg alpha 30d: `2.19%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183940

- Strategy: `short_term_auto_00109`
- Description: switch transform momentum_63 zscore->rank; remove filter momentum_20
- Metric: `0.022612`
- Avg 30d return: `3.75%`
- Hit rate: `67.07%`
- Median 30d return: `3.45%`
- Worst decile 30d return: `-4.33%`
- Avg alpha 30d: `2.12%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183943

- Strategy: `short_term_auto_00110`
- Description: adv feature adv_63->adv_20; min adv 50000000->75000000
- Metric: `0.026722`
- Avg 30d return: `4.28%`
- Hit rate: `71.95%`
- Median 30d return: `4.03%`
- Worst decile 30d return: `-7.86%`
- Avg alpha 30d: `2.65%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183946

- Strategy: `short_term_auto_00111`
- Description: add filter price_vs_ma_200 > 0.05; min adv 50000000->75000000
- Metric: `0.019608`
- Avg 30d return: `3.25%`
- Hit rate: `67.68%`
- Median 30d return: `3.50%`
- Worst decile 30d return: `-5.75%`
- Avg alpha 30d: `1.62%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183948

- Strategy: `short_term_auto_00112`
- Description: remove filter price_vs_ma_200; remove filter price_vs_ma_50
- Metric: `0.029919`
- Avg 30d return: `4.67%`
- Hit rate: `73.33%`
- Median 30d return: `4.42%`
- Worst decile 30d return: `-7.47%`
- Avg alpha 30d: `3.07%`
- Num vintages: `165`
- Status: `discard`
## st30-20260312-183951

- Strategy: `short_term_auto_00113`
- Description: add score term momentum_252 (rank)
- Metric: `0.032296`
- Avg 30d return: `4.88%`
- Hit rate: `75.00%`
- Median 30d return: `4.95%`
- Worst decile 30d return: `-6.55%`
- Avg alpha 30d: `3.25%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183954

- Strategy: `short_term_auto_00114`
- Description: switch transform positive_day_ratio_20 rank->zscore; remove filter distance_to_126d_high; remove filter price_vs_ma_200
- Metric: `0.032295`
- Avg 30d return: `4.86%`
- Hit rate: `75.15%`
- Median 30d return: `5.35%`
- Worst decile 30d return: `-6.57%`
- Avg alpha 30d: `3.26%`
- Num vintages: `165`
- Status: `discard`
## st30-20260312-183957

- Strategy: `short_term_auto_00115`
- Description: add score term positive_day_ratio_20 (rank); add filter price_vs_ma_200 > 0.05
- Metric: `0.019902`
- Avg 30d return: `3.24%`
- Hit rate: `68.90%`
- Median 30d return: `3.50%`
- Worst decile 30d return: `-6.02%`
- Avg alpha 30d: `1.62%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-183959

- Strategy: `short_term_auto_00116`
- Description: add filter distance_to_63d_high > -0.05; switch transform volume_acceleration_10 rank->zscore; add score term price_vs_ma_50 (rank)
- Metric: `0.028820`
- Avg 30d return: `4.28%`
- Hit rate: `75.61%`
- Median 30d return: `4.28%`
- Worst decile 30d return: `-6.44%`
- Avg alpha 30d: `2.66%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184002

- Strategy: `short_term_auto_00117`
- Description: min adv 50000000->75000000; switch transform momentum_63 zscore->rank
- Metric: `0.021840`
- Avg 30d return: `3.61%`
- Hit rate: `68.29%`
- Median 30d return: `2.96%`
- Worst decile 30d return: `-5.85%`
- Avg alpha 30d: `1.98%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184005

- Strategy: `short_term_auto_00118`
- Description: tweak weight volume_acceleration_10 0.25->0.10; portfolio size 10->12; replace score feature volume_acceleration_10->volatility_10
- Metric: `0.029049`
- Avg 30d return: `4.36%`
- Hit rate: `75.61%`
- Median 30d return: `4.42%`
- Worst decile 30d return: `-7.13%`
- Avg alpha 30d: `2.74%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184007

- Strategy: `short_term_auto_00119`
- Description: switch transform positive_day_ratio_20 rank->zscore; remove filter distance_to_126d_high; tweak weight positive_day_ratio_20 -0.05->-0.10
- Metric: `0.032060`
- Avg 30d return: `4.78%`
- Hit rate: `76.22%`
- Median 30d return: `5.15%`
- Worst decile 30d return: `-6.93%`
- Avg alpha 30d: `3.15%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184010

- Strategy: `short_term_auto_00120`
- Description: tweak filter momentum_63 0.0->0.1
- Metric: `0.020359`
- Avg 30d return: `3.33%`
- Hit rate: `69.51%`
- Median 30d return: `3.61%`
- Worst decile 30d return: `-7.03%`
- Avg alpha 30d: `1.70%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184013

- Strategy: `short_term_auto_00121`
- Description: add filter momentum_20 > 0.05; tweak filter momentum_20 0.0->0.05; add score term momentum_63 (rank)
- Metric: `0.030115`
- Avg 30d return: `4.54%`
- Hit rate: `75.61%`
- Median 30d return: `4.21%`
- Worst decile 30d return: `-7.26%`
- Avg alpha 30d: `2.91%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184016

- Strategy: `short_term_auto_00122`
- Description: no-op mutation fallback
- Metric: `0.032646`
- Avg 30d return: `4.94%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.07%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-184018

- Strategy: `short_term_auto_00123`
- Description: tweak filter ma_50_over_ma_200 0.0->0.02; switch transform volatility_20 rank->zscore
- Metric: `0.018917`
- Avg 30d return: `3.12%`
- Hit rate: `68.29%`
- Median 30d return: `2.41%`
- Worst decile 30d return: `-6.34%`
- Avg alpha 30d: `1.50%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184021

- Strategy: `short_term_auto_00124`
- Description: remove filter distance_to_126d_high
- Metric: `0.032646`
- Avg 30d return: `4.94%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.07%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-184024

- Strategy: `short_term_auto_00125`
- Description: replace score feature momentum_63->relative_volume_20; portfolio size 10->8; switch transform positive_day_ratio_20 rank->zscore
- Metric: `0.017981`
- Avg 30d return: `3.07%`
- Hit rate: `66.46%`
- Median 30d return: `2.90%`
- Worst decile 30d return: `-6.53%`
- Avg alpha 30d: `1.44%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184026

- Strategy: `short_term_auto_00126`
- Description: portfolio size 10->8; replace score feature volume_acceleration_10->positive_day_ratio_20
- Metric: `0.032618`
- Avg 30d return: `5.03%`
- Hit rate: `74.39%`
- Median 30d return: `5.11%`
- Worst decile 30d return: `-7.53%`
- Avg alpha 30d: `3.40%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184029

- Strategy: `short_term_auto_00127`
- Description: switch transform momentum_63 zscore->rank; portfolio size 10->8; portfolio size 8->10
- Metric: `0.023956`
- Avg 30d return: `3.85%`
- Hit rate: `68.90%`
- Median 30d return: `3.45%`
- Worst decile 30d return: `-4.17%`
- Avg alpha 30d: `2.22%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184032

- Strategy: `short_term_auto_00128`
- Description: add filter relative_volume_20 > 0.9; portfolio size 10->8
- Metric: `0.022390`
- Avg 30d return: `3.74%`
- Hit rate: `68.10%`
- Median 30d return: `3.73%`
- Worst decile 30d return: `-6.73%`
- Avg alpha 30d: `2.19%`
- Num vintages: `163`
- Status: `discard`
## st30-20260312-184034

- Strategy: `short_term_auto_00129`
- Description: no-op mutation fallback
- Metric: `0.032646`
- Avg 30d return: `4.94%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.07%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-184037

- Strategy: `short_term_auto_00130`
- Description: remove filter price_vs_ma_50
- Metric: `0.031185`
- Avg 30d return: `4.71%`
- Hit rate: `75.61%`
- Median 30d return: `4.51%`
- Worst decile 30d return: `-7.36%`
- Avg alpha 30d: `3.09%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184039

- Strategy: `short_term_auto_00131`
- Description: remove filter momentum_20
- Metric: `0.032088`
- Avg 30d return: `4.84%`
- Hit rate: `76.22%`
- Median 30d return: `4.35%`
- Worst decile 30d return: `-8.03%`
- Avg alpha 30d: `3.21%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184042

- Strategy: `short_term_auto_00132`
- Description: tweak weight momentum_63 0.25->0.35; tweak filter price_vs_ma_200 0.05->0.0
- Metric: `0.032527`
- Avg 30d return: `4.84%`
- Hit rate: `76.22%`
- Median 30d return: `4.38%`
- Worst decile 30d return: `-6.83%`
- Avg alpha 30d: `3.21%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184044

- Strategy: `short_term_auto_00133`
- Description: add filter volatility_20 < 0.35
- Metric: `0.016471`
- Avg 30d return: `2.67%`
- Hit rate: `68.94%`
- Median 30d return: `2.77%`
- Worst decile 30d return: `-5.42%`
- Avg alpha 30d: `1.14%`
- Num vintages: `161`
- Status: `discard`
## st30-20260312-184047

- Strategy: `short_term_auto_00134`
- Description: add score term price_vs_ma_20 (zscore)
- Metric: `0.028843`
- Avg 30d return: `4.56%`
- Hit rate: `71.34%`
- Median 30d return: `4.06%`
- Worst decile 30d return: `-5.86%`
- Avg alpha 30d: `2.93%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184050

- Strategy: `short_term_auto_00135`
- Description: tweak weight positive_day_ratio_20 -0.05->-0.10
- Metric: `0.031203`
- Avg 30d return: `4.73%`
- Hit rate: `75.61%`
- Median 30d return: `4.55%`
- Worst decile 30d return: `-7.63%`
- Avg alpha 30d: `3.10%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184052

- Strategy: `short_term_auto_00136`
- Description: no-op mutation fallback
- Metric: `0.032646`
- Avg 30d return: `4.94%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.07%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-184055

- Strategy: `short_term_auto_00137`
- Description: switch transform positive_day_ratio_20 rank->zscore; remove filter distance_to_126d_high
- Metric: `0.028551`
- Avg 30d return: `4.57%`
- Hit rate: `71.34%`
- Median 30d return: `4.60%`
- Worst decile 30d return: `-7.18%`
- Avg alpha 30d: `2.94%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184058

- Strategy: `short_term_auto_00138`
- Description: add score term momentum_20 (rank); replace score feature momentum_20->distance_to_126d_high; replace score feature volume_acceleration_10->distance_to_126d_high
- Metric: `0.027988`
- Avg 30d return: `4.42%`
- Hit rate: `72.56%`
- Median 30d return: `4.36%`
- Worst decile 30d return: `-7.57%`
- Avg alpha 30d: `2.79%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184100

- Strategy: `short_term_auto_00139`
- Description: tweak filter momentum_20 0.0->0.08; remove filter distance_to_126d_high
- Metric: `0.025686`
- Avg 30d return: `4.07%`
- Hit rate: `72.39%`
- Median 30d return: `3.93%`
- Worst decile 30d return: `-7.84%`
- Avg alpha 30d: `2.52%`
- Num vintages: `163`
- Status: `discard`
## st30-20260312-184103

- Strategy: `short_term_auto_00140`
- Description: no-op mutation fallback
- Metric: `0.032646`
- Avg 30d return: `4.94%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.07%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-184105

- Strategy: `short_term_auto_00141`
- Description: switch transform momentum_63 zscore->rank
- Metric: `0.023956`
- Avg 30d return: `3.85%`
- Hit rate: `68.90%`
- Median 30d return: `3.45%`
- Worst decile 30d return: `-4.17%`
- Avg alpha 30d: `2.22%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184108

- Strategy: `short_term_auto_00142`
- Description: no-op mutation fallback
- Metric: `0.032646`
- Avg 30d return: `4.94%`
- Hit rate: `75.00%`
- Median 30d return: `4.40%`
- Worst decile 30d return: `-7.07%`
- Avg alpha 30d: `3.32%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-184110

- Strategy: `short_term_auto_00143`
- Description: portfolio size 10->8; replace score feature momentum_63->volatility_20
- Metric: `0.011393`
- Avg 30d return: `1.95%`
- Hit rate: `65.24%`
- Median 30d return: `2.43%`
- Worst decile 30d return: `-5.81%`
- Avg alpha 30d: `0.33%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184113

- Strategy: `short_term_auto_00144`
- Description: drop score term momentum_20 (rank)
- Metric: `0.016616`
- Avg 30d return: `2.92%`
- Hit rate: `64.02%`
- Median 30d return: `2.95%`
- Worst decile 30d return: `-5.75%`
- Avg alpha 30d: `1.29%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184116

- Strategy: `short_term_auto_00145`
- Description: add score term volatility_60 (rank); portfolio size 10->8
- Metric: `0.032262`
- Avg 30d return: `4.92%`
- Hit rate: `75.00%`
- Median 30d return: `4.88%`
- Worst decile 30d return: `-7.43%`
- Avg alpha 30d: `3.30%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184118

- Strategy: `short_term_auto_00146`
- Description: add score term momentum_5 (rank)
- Metric: `0.032082`
- Avg 30d return: `4.81%`
- Hit rate: `76.22%`
- Median 30d return: `3.90%`
- Worst decile 30d return: `-7.35%`
- Avg alpha 30d: `3.18%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184122

- Strategy: `short_term_auto_00147`
- Description: add score term traded_value_ratio_20 (zscore); add score term volume_acceleration_10 (zscore)
- Metric: `0.024089`
- Avg 30d return: `3.88%`
- Hit rate: `70.12%`
- Median 30d return: `3.11%`
- Worst decile 30d return: `-6.44%`
- Avg alpha 30d: `2.25%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184125

- Strategy: `short_term_auto_00148`
- Description: add filter ma_50_over_ma_200 > 0.02
- Metric: `0.020779`
- Avg 30d return: `3.39%`
- Hit rate: `68.90%`
- Median 30d return: `3.47%`
- Worst decile 30d return: `-6.27%`
- Avg alpha 30d: `1.77%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184127

- Strategy: `short_term_auto_00149`
- Description: tweak filter distance_to_126d_high -0.08->-0.1; tweak weight momentum_20 0.35->0.40; min adv 50000000->75000000
- Metric: `0.020067`
- Avg 30d return: `3.34%`
- Hit rate: `67.07%`
- Median 30d return: `3.60%`
- Worst decile 30d return: `-5.37%`
- Avg alpha 30d: `1.72%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184128

- Strategy: `short_term_auto_00150`
- Description: add score term volatility_60 (rank); portfolio size 10->8; add score term momentum_252 (rank)
- Metric: `0.033019`
- Avg 30d return: `5.16%`
- Hit rate: `73.78%`
- Median 30d return: `4.89%`
- Worst decile 30d return: `-8.36%`
- Avg alpha 30d: `3.54%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-184129

- Strategy: `short_term_auto_00151`
- Description: portfolio size 8->12; min mcap 10000000000->20000000000; replace score feature volatility_60->distance_to_63d_high
- Metric: `0.027296`
- Avg 30d return: `4.30%`
- Hit rate: `72.56%`
- Median 30d return: `4.44%`
- Worst decile 30d return: `-7.49%`
- Avg alpha 30d: `2.68%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-184130

- Strategy: `short_term_auto_00152`
- Description: replace score feature positive_day_ratio_20->momentum_63; min mcap 10000000000->20000000000
- Metric: `0.028124`
- Avg 30d return: `4.61%`
- Hit rate: `70.73%`
- Median 30d return: `4.52%`
- Worst decile 30d return: `-8.27%`
- Avg alpha 30d: `2.98%`
- Num vintages: `164`
- Status: `discard`
## st30-20260312-185742

- Strategy: `short_term_auto_00150`
- Description: replace weak positive_day_ratio term with ma_50_over_ma_200 trend quality score
- Metric: `0.033735`
- Avg 30d return: `5.14%`
- Hit rate: `75.61%`
- Median 30d return: `4.67%`
- Worst decile 30d return: `-8.23%`
- Avg alpha 30d: `3.52%`
- Num vintages: `164`
- Status: `keep`
## st30-20260312-192116

- Strategy: `agent_concentrated_breakout_v1`
- Description: concentrate to 1 stock with strong extension above ma_50 and ma_200 plus volume confirmation
- Metric: `0.039451`
- Avg 30d return: `8.78%`
- Hit rate: `59.57%`
- Median 30d return: `5.07%`
- Worst decile 30d return: `-13.35%`
- Avg alpha 30d: `7.40%`
- Num vintages: `141`
- Status: `keep`
## st30-20260312-193339

- Strategy: `agent_breakout_quality_v2`
- Description: add volatility contraction and stronger breakout quality filters to concentrated 1-stock strategy
- Metric: `0.039851`
- Avg 30d return: `8.87%`
- Hit rate: `60.00%`
- Median 30d return: `5.13%`
- Worst decile 30d return: `-14.31%`
- Avg alpha 30d: `7.35%`
- Num vintages: `120`
- Status: `keep`
## st30-20260312-193410

- Strategy: `agent_quarterly_quality_v1`
- Description: switch to quarterly high-conviction entries with simple long-term trend-quality ranking
- Metric: `0.045488`
- Avg 30d return: `8.96%`
- Hit rate: `62.75%`
- Median 30d return: `6.54%`
- Worst decile 30d return: `-9.95%`
- Avg alpha 30d: `7.49%`
- Num vintages: `51`
- Status: `keep`
## st30-20260312-200034

- Strategy: `agent_iter_monthly_concentrated_v1`
- Description: iteration 1: monthly concentrated breakout with extension plus volume confirmation
- Metric: `0.039451`
- Avg 30d return: `8.78%`
- Hit rate: `59.57%`
- Median 30d return: `5.07%`
- Worst decile 30d return: `-13.35%`
- Avg alpha 30d: `7.40%`
- Num vintages: `141`
- Status: `discard`
## st30-20260312-200100

- Strategy: `agent_iter_monthly_quality_v2`
- Description: iteration 2: monthly breakout quality with volatility contraction and stronger trend extension
- Metric: `0.039851`
- Avg 30d return: `8.87%`
- Hit rate: `60.00%`
- Median 30d return: `5.13%`
- Worst decile 30d return: `-14.31%`
- Avg alpha 30d: `7.35%`
- Num vintages: `120`
- Status: `discard`
## st30-20260312-200127

- Strategy: `agent_iter_weekly_quality_v1`
- Description: iteration 3: weekly one-stock quality breakout using simple trend ranking
- Metric: `0.017489`
- Avg 30d return: `4.57%`
- Hit rate: `52.96%`
- Median 30d return: `1.51%`
- Worst decile 30d return: `-17.40%`
- Avg alpha 30d: `3.19%`
- Num vintages: `608`
- Status: `discard`
## st30-20260312-200146

- Strategy: `agent_iter_weekly_quality_v2`
- Description: iteration 4: weekly two-stock quality breakout using simple trend ranking
- Metric: `0.020039`
- Avg 30d return: `4.41%`
- Hit rate: `58.13%`
- Median 30d return: `2.61%`
- Worst decile 30d return: `-13.62%`
- Avg alpha 30d: `3.02%`
- Num vintages: `609`
- Status: `discard`
## st30-20260312-200214

- Strategy: `agent_iter_quarterly_momentumblend_v2`
- Description: iteration 5: quarterly one-stock breakout with added momentum blend and volatility penalty
- Metric: `0.047057`
- Avg 30d return: `8.83%`
- Hit rate: `68.00%`
- Median 30d return: `7.43%`
- Worst decile 30d return: `-12.83%`
- Avg alpha 30d: `7.47%`
- Num vintages: `50`
- Status: `keep`

## Program-Compliant Batch

- Ran a strict program-compliant batch with `portfolio_size >= 5`, `holding_days = 30`, and `min_vintages = 80`.
- `agent_program_baseline_v1` remains the best strategy on the primary objective `average_total_return_30d`.
- Program decision:
- `agent_program_baseline_v1` kept with avg 30d return `5.16%`.
- `agent_program_trendquality_v2` not kept because avg 30d return fell slightly to `5.14%` despite a higher composite metric.
- `agent_program_volumefilter_v3` not kept because avg 30d return fell to `3.62%`.
- `agent_program_size6_v4` not kept because avg 30d return fell slightly to `5.14%`.
## st30-20260313-032831

- Strategy: `agent_program_baseline_v1`
- Description: program iteration 1: restore strongest known compliant monthly 8-stock breakout baseline
- Metric: `0.033019`
- Avg 30d return: `5.16%`
- Hit rate: `73.78%`
- Median 30d return: `4.89%`
- Worst decile 30d return: `-8.36%`
- Avg alpha 30d: `3.54%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-032852

- Strategy: `agent_program_trendquality_v2`
- Description: program iteration 2: replace weak positive-day penalty with ma_50_over_ma_200 trend-quality score
- Metric: `0.033735`
- Avg 30d return: `5.14%`
- Hit rate: `75.61%`
- Median 30d return: `4.67%`
- Worst decile 30d return: `-8.23%`
- Avg alpha 30d: `3.52%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-032930

- Strategy: `agent_program_volumefilter_v3`
- Description: program iteration 3: add explicit relative-volume confirmation to the monthly 8-stock breakout baseline
- Metric: `0.021596`
- Avg 30d return: `3.62%`
- Hit rate: `68.10%`
- Median 30d return: `3.64%`
- Worst decile 30d return: `-6.73%`
- Avg alpha 30d: `2.07%`
- Num vintages: `163`
- Status: `discard`
## st30-20260313-033001

- Strategy: `agent_program_size6_v4`
- Description: program iteration 4: reduce monthly breakout basket from 8 stocks to 6
- Metric: `0.030710`
- Avg 30d return: `5.14%`
- Hit rate: `69.51%`
- Median 30d return: `5.30%`
- Worst decile 30d return: `-8.75%`
- Avg alpha 30d: `3.51%`
- Num vintages: `164`
- Status: `discard`

## st30-20260313-034647

- Strategy: `agent_program_baseline_v1`
- Description: json logging validation for current baseline
- Metric: `0.033019`
- Avg 30d return: `5.16%`
- Hit rate: `73.78%`
- Median 30d return: `4.89%`
- Worst decile 30d return: `-8.36%`
- Best rise 30d return: `51.37%`
- Avg alpha 30d: `3.54%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-034935

- Strategy: `agent_program_baseline_v1`
- Description: sync baseline summary with best rise return in json history
- Metric: `0.033019`
- Avg 30d return: `5.16%`
- Hit rate: `73.78%`
- Median 30d return: `4.89%`
- Worst decile 30d return: `-8.36%`
- Best rise 30d return: `51.37%`
- Avg alpha 30d: `3.54%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-062640

- Strategy: `agent_extension_cap_v1`
- Description: extension-aware iteration 1: cap price_vs_ma_20 and ma_20_over_ma_50 to avoid overextended breakouts
- Metric: `0.023058`
- Avg 30d return: `3.61%`
- Hit rate: `71.95%`
- Median 30d return: `3.05%`
- Worst decile 30d return: `-5.77%`
- Best rise 30d return: `38.72%`
- Avg alpha 30d: `1.98%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-062703

- Strategy: `agent_fresh_base_v2`
- Description: extension-aware iteration 2: favor fresher base setups slightly below highs with lighter price extension
- Metric: `0.020933`
- Avg 30d return: `3.55%`
- Hit rate: `67.68%`
- Median 30d return: `3.66%`
- Worst decile 30d return: `-7.28%`
- Best rise 30d return: `34.63%`
- Avg alpha 30d: `1.93%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-062728

- Strategy: `agent_soft_extension_penalty_v3`
- Description: extension-aware iteration 3: keep breakout filters but softly penalize price extension above near-term moving averages
- Metric: `0.031972`
- Avg 30d return: `5.14%`
- Hit rate: `71.34%`
- Median 30d return: `5.10%`
- Worst decile 30d return: `-7.79%`
- Best rise 30d return: `43.08%`
- Avg alpha 30d: `3.51%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-062753

- Strategy: `agent_liquidity_reset_v4`
- Description: extension-aware iteration 4: add traded-value expansion confirmation alongside soft extension penalties
- Metric: `0.031184`
- Avg 30d return: `5.09%`
- Hit rate: `70.73%`
- Median 30d return: `5.09%`
- Worst decile 30d return: `-8.36%`
- Best rise 30d return: `43.08%`
- Avg alpha 30d: `3.47%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-062817

- Strategy: `agent_concentrated_extension_v5`
- Description: extension-aware iteration 5: concentrate into 6 names while softly penalizing near-term extension
- Metric: `0.031969`
- Avg 30d return: `5.33%`
- Hit rate: `70.12%`
- Median 30d return: `4.89%`
- Worst decile 30d return: `-9.12%`
- Best rise 30d return: `49.87%`
- Avg alpha 30d: `3.71%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-062857

- Strategy: `agent_concentrated_extension_v6`
- Description: extension-aware iteration 6: add parabolic momentum-acceleration penalty on top of concentrated extension-aware basket
- Metric: `0.031716`
- Avg 30d return: `5.27%`
- Hit rate: `70.73%`
- Median 30d return: `4.68%`
- Worst decile 30d return: `-9.61%`
- Best rise 30d return: `49.87%`
- Avg alpha 30d: `3.65%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-062942

- Strategy: `agent_concentrated_extension_v5`
- Description: promote best extension-aware strategy after focused iteration batch
- Metric: `0.031969`
- Avg 30d return: `5.33%`
- Hit rate: `70.12%`
- Median 30d return: `4.89%`
- Worst decile 30d return: `-9.12%`
- Best rise 30d return: `49.87%`
- Avg alpha 30d: `3.71%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-091629

- Strategy: `agent_base_template_v1`
- Description: base identification iteration 1: exact 20-day tight-base template with volume confirmation
- Metric: `0.006577`
- Avg 30d return: `1.34%`
- Hit rate: `56.95%`
- Median 30d return: `0.82%`
- Worst decile 30d return: `-7.26%`
- Best rise 30d return: `28.11%`
- Avg alpha 30d: `-0.27%`
- Num vintages: `151`
- Status: `discard`
## st30-20260313-091648

- Strategy: `agent_base_template_v2`
- Description: base identification iteration 2: loosen 20-day base width and volume confirmation
- Metric: `0.006641`
- Avg 30d return: `1.37%`
- Hit rate: `56.10%`
- Median 30d return: `1.12%`
- Worst decile 30d return: `-7.60%`
- Best rise 30d return: `25.41%`
- Avg alpha 30d: `-0.26%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-091716

- Strategy: `agent_base_hybrid_v3`
- Description: base identification iteration 3: add tight-base and volume-confirmation overlay to the better breakout framework
- Metric: `0.009881`
- Avg 30d return: `1.86%`
- Hit rate: `61.01%`
- Median 30d return: `2.00%`
- Worst decile 30d return: `-7.24%`
- Best rise 30d return: `22.92%`
- Avg alpha 30d: `0.42%`
- Num vintages: `159`
- Status: `discard`
## st30-20260313-091741

- Strategy: `agent_base_quality_v4`
- Description: base identification iteration 4: use base tightness as a soft score penalty inside the stronger breakout framework
- Metric: `0.030304`
- Avg 30d return: `5.14%`
- Hit rate: `69.51%`
- Median 30d return: `5.11%`
- Worst decile 30d return: `-9.61%`
- Best rise 30d return: `53.03%`
- Avg alpha 30d: `3.51%`
- Num vintages: `164`
- Status: `discard`
## st30-20260313-091804

- Strategy: `agent_base_quality_v5`
- Description: base identification iteration 5: reduce the base-tightness penalty to a lighter overlay
- Metric: `0.031947`
- Avg 30d return: `5.26%`
- Hit rate: `71.34%`
- Median 30d return: `4.89%`
- Worst decile 30d return: `-9.61%`
- Best rise 30d return: `49.87%`
- Avg alpha 30d: `3.64%`
- Num vintages: `164`
- Status: `discard`