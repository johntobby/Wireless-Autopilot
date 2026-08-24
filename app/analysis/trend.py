from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class TrendMetric:
    name: str
    start_value: float
    end_value: float
    change: float
    rate_per_step: float
    direction: str


@dataclass
class FailurePrediction:
    risk_score: float
    status: str
    horizon_steps: int | None
    reasons: list[str]


def calculate_trend(
    timeline: pd.DataFrame,
    column: str,
) -> TrendMetric:
    """
    Calculate the direction and rate of change
    for a telemetry metric.
    """

    values = timeline[column].astype(float).to_numpy()

    if len(values) < 2:
        raise ValueError(
            "At least two observations are required."
        )

    x = np.arange(len(values))

    slope = float(
        np.polyfit(x, values, 1)[0]
    )

    start_value = float(values[0])
    end_value = float(values[-1])

    change = end_value - start_value

    if slope > 0.001:
        direction = "INCREASING"
    elif slope < -0.001:
        direction = "DECREASING"
    else:
        direction = "STABLE"

    return TrendMetric(
        name=column,
        start_value=round(start_value, 2),
        end_value=round(end_value, 2),
        change=round(change, 2),
        rate_per_step=round(slope, 4),
        direction=direction,
    )


def calculate_failure_prediction(
    timeline: pd.DataFrame,
) -> FailurePrediction:
    """
    Estimate degradation risk from multiple trend signals.

    This is a prototype risk model, not a calibrated
    production failure predictor.
    """

    utilization = calculate_trend(
        timeline,
        "channel_utilization_pct",
    )

    retry = calculate_trend(
        timeline,
        "retry_rate_pct",
    )

    throughput = calculate_trend(
        timeline,
        "throughput_mbps",
    )

    latency = calculate_trend(
        timeline,
        "latency_ms",
    )

    risk = 0.0
    reasons: list[str] = []

    # ---------------------------------------------------------
    # CHANNEL UTILIZATION
    # ---------------------------------------------------------

    if utilization.end_value >= 90:
        risk += 30
        reasons.append(
            "Channel utilization is above 90%."
        )
    elif utilization.end_value >= 80:
        risk += 20
        reasons.append(
            "Channel utilization is above 80%."
        )

    if utilization.rate_per_step > 0.5:
        risk += 10
        reasons.append(
            "Channel utilization is rising rapidly."
        )

    # ---------------------------------------------------------
    # RETRIES
    # ---------------------------------------------------------

    if retry.end_value >= 12:
        risk += 25
        reasons.append(
            "Retry rate has reached a high level."
        )
    elif retry.end_value >= 8:
        risk += 15
        reasons.append(
            "Retry rate is elevated."
        )

    if retry.rate_per_step > 0.3:
        risk += 10
        reasons.append(
            "Retry rate is increasing over time."
        )

    # ---------------------------------------------------------
    # THROUGHPUT
    # ---------------------------------------------------------

    if throughput.rate_per_step < -1.0:
        risk += 20
        reasons.append(
            "Throughput is declining rapidly."
        )
    elif throughput.rate_per_step < -0.5:
        risk += 12
        reasons.append(
            "Throughput is steadily declining."
        )

    # ---------------------------------------------------------
    # LATENCY
    # ---------------------------------------------------------

    if latency.end_value >= 45:
        risk += 20
        reasons.append(
            "Latency has reached a high level."
        )
    elif latency.end_value >= 35:
        risk += 10
        reasons.append(
            "Latency is elevated."
        )

    if latency.rate_per_step > 0.5:
        risk += 10
        reasons.append(
            "Latency is increasing."
        )

    risk = min(
        max(risk, 0.0),
        100.0,
    )

    # ---------------------------------------------------------
    # STATUS
    # ---------------------------------------------------------

    if risk >= 75:
        status = "FAILURE IMMINENT"
    elif risk >= 50:
        status = "HIGH RISK"
    elif risk >= 25:
        status = "DEGRADING"
    else:
        status = "STABLE"

    # ---------------------------------------------------------
    # ESTIMATE HORIZON
    # ---------------------------------------------------------

    horizon_steps: int | None = None

    if (
        throughput.rate_per_step < 0
        and throughput.end_value > 0
    ):
        estimated_steps = int(
            max(
                1,
                throughput.end_value
                / abs(
                    throughput.rate_per_step
                ),
            )
        )

        horizon_steps = estimated_steps

    return FailurePrediction(
        risk_score=round(risk, 2),
        status=status,
        horizon_steps=horizon_steps,
        reasons=reasons,
    )