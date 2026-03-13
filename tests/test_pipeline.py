from __future__ import annotations

from quantpilot.config import ResearchConfig
from quantpilot.search_agent import run_research


def test_synthetic_research_pipeline_runs(tmp_path):
    config = ResearchConfig()
    config.data.use_synthetic_data = True
    config.data.synthetic_stocks = 45
    config.data.output_dir = tmp_path
    config.backtest.start_date = "2016-01-01"
    config.backtest.end_date = "2022-12-31"
    config.search.iterations = 30
    config.search.elite_size = 10
    config.search.max_expression_depth = 2
    results = run_research(config)

    best = results["best"]
    assert best.reward != 0.0
    assert best.num_vintages >= config.backtest.min_forward_vintages
    assert not results["final_portfolio"].empty
    assert (tmp_path / "leaderboard.csv").exists()
    assert (tmp_path / "final_portfolio.csv").exists()
    assert (tmp_path / "forward_vintages.csv").exists()
