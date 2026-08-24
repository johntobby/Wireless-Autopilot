from __future__ import annotations

from typing import Any

import pandas as pd

from app.analysis.trend import (
    calculate_failure_prediction,
    calculate_trend,
)


TRACKED_METRICS = [
    "channel_utilization_pct",
    "retry_rate_pct",
    "throughput_mbps",
    "latency_ms",
]


def analyze_trajectory(
    timeline: pd.DataFrame,
) -> dict[str, Any]:
    """
    Analyze the trajectory of a simulated wireless network.

    Returns deterministic trend information and failure risk.
    """

    trends: dict[str, dict[str, Any]] = {}

    for metric in TRACKED_METRICS:
        trend = calculate_trend(
            timeline,
            metric,
        )

        trends[metric] = {
            "start": trend.start_value,
            "end": trend.end_value,
            "change": trend.change,
            "rate_per_step": trend.rate_per_step,
            "direction": trend.direction,
        }

    prediction = calculate_failure_prediction(
        timeline
    )

    return {
        "trends": trends,
        "failure_prediction": {
            "risk_score": prediction.risk_score,
            "status": prediction.status,
            "horizon_steps": prediction.horizon_steps,
            "reasons": prediction.reasons,
        },
    }