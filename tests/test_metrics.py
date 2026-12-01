"""Unit tests for MetricsTracker and Cost Accounting (src/common/metrics.py)."""

import json

from src.common.metrics import MetricsTracker, calculate_cost


def test_calculate_cost():
    # 1,000,000 input tokens = $0.10, 1,000,000 output tokens = $0.40
    cost = calculate_cost(1_000_000, 1_000_000)
    assert abs(cost - 0.50) < 1e-4

    # Typical run: 2,000 in, 500 out
    run_cost = calculate_cost(2000, 500)
    assert run_cost > 0.0
    assert run_cost < 0.001  # Less than a tenth of a cent


def test_metrics_tracker_logging(tmp_path):
    metrics_file = tmp_path / "test_metrics.jsonl"
    tracker = MetricsTracker(metrics_file=str(metrics_file))

    tracker.start(model="gemini-2.5-flash")
    run_metrics = tracker.finish(
        tokens_in=1500,
        tokens_out=400,
        run_id="run-abc",
        agent="bid_leveling",
    )

    assert run_metrics.model == "gemini-2.5-flash"
    assert run_metrics.tokens_in == 1500
    assert run_metrics.tokens_out == 400
    assert run_metrics.est_cost_usd > 0.0
    assert run_metrics.latency_s >= 0.0

    # Verify JSONL log record on disk
    assert metrics_file.exists()
    lines = metrics_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["run_id"] == "run-abc"
    assert record["agent"] == "bid_leveling"
    assert record["tokens_in"] == 1500
