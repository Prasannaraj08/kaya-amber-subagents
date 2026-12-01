"""Execution Metrics Logger and Cost Accounting.

Logs per-run token usage, latency, and estimated USD cost to runs/metrics.jsonl.
"""

import json
import time
from pathlib import Path

from src.common.schema import RunMetrics

# Gemini Flash pricing constants (approximate USD per 1M tokens)
# $0.10 / 1M input tokens, $0.40 / 1M output tokens (conservative estimate)
COST_PER_INPUT_TOKEN = 0.10 / 1_000_000
COST_PER_OUTPUT_TOKEN = 0.40 / 1_000_000


def calculate_cost(tokens_in: int, tokens_out: int) -> float:
    """Calculate estimated inference cost in USD."""
    return round((tokens_in * COST_PER_INPUT_TOKEN) + (tokens_out * COST_PER_OUTPUT_TOKEN), 6)


class MetricsTracker:
    """Tracks latency, token usage, and persists metrics to runs/metrics.jsonl."""

    def __init__(self, metrics_file: str = "runs/metrics.jsonl"):
        self.metrics_file = Path(metrics_file)
        self.metrics_file.parent.mkdir(parents=True, exist_ok=True)
        self.start_time: float | None = None
        self.model_name: str = "unknown"

    def start(self, model: str = "gemini-2.5-flash") -> None:
        """Start tracking run duration."""
        self.model_name = model
        self.start_time = time.perf_counter()

    def finish(
        self,
        tokens_in: int = 0,
        tokens_out: int = 0,
        run_id: str | None = None,
        agent: str | None = None,
    ) -> RunMetrics:
        """Stop timing, log metrics, and return RunMetrics object."""
        latency = 0.0
        if self.start_time is not None:
            latency = round(time.perf_counter() - self.start_time, 4)

        est_cost = calculate_cost(tokens_in, tokens_out)

        metrics = RunMetrics(
            model=self.model_name,
            latency_s=latency,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            est_cost_usd=est_cost,
        )

        # Append to runs/metrics.jsonl
        record = {
            "timestamp": time.time(),
            "run_id": run_id or "run",
            "agent": agent or "unknown",
            **metrics.model_dump(),
        }
        try:
            with open(self.metrics_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")
        except OSError:
            pass  # Fallback gracefully if filesystem locked

        return metrics
