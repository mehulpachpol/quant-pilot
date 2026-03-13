from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class UniverseConfig:
    min_market_cap_inr: float = 10_000_000_000.0
    min_adv_inr: float = 50_000_000.0
    adv_lookback_days: int = 63


@dataclass(slots=True)
class BacktestConfig:
    start_date: str = "2012-01-01"
    end_date: str | None = None
    top_n: int = 10
    rebalance_frequency: str = "Q"
    risk_free_rate: float = 0.0
    forward_horizon_years: int = 3
    min_forward_vintages: int = 8


@dataclass(slots=True)
class SearchConfig:
    iterations: int = 500
    max_expression_depth: int = 3
    elite_size: int = 40
    mutation_probability: float = 0.45
    combination_probability: float = 0.25
    combine_top_k: int = 5
    max_combination_terms: int = 3
    random_seed: int = 7
    segment_years: int = 4


@dataclass(slots=True)
class DataConfig:
    data_dir: Path = Path("data")
    output_dir: Path = Path("output")
    prices_filename: str = "prices.parquet"
    fundamentals_filename: str = "fundamentals.parquet"
    benchmark_filename: str = "benchmark.parquet"
    universe_filename: str = "universe.parquet"
    use_synthetic_data: bool = False
    synthetic_stocks: int = 120


@dataclass(slots=True)
class ResearchConfig:
    data: DataConfig = field(default_factory=DataConfig)
    universe: UniverseConfig = field(default_factory=UniverseConfig)
    backtest: BacktestConfig = field(default_factory=BacktestConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
