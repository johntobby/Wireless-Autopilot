from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class HealthResult:
    signal_score: float
    congestion_score: float
    reliability_score: float
    latency_score: float
    overall_score: float
    status: str


def clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    return max(minimum, min(value, maximum))


def calculate_health(row: pd.Series) -> HealthResult:
    """
    Convert raw wireless telemetry into understandable health scores.
    """

    # RSSI:
    # Around -45 dBm is excellent, while -85 dBm is very weak.
    signal_score = (row["rssi_dbm"] + 85) / 40 * 100
    signal_score = clamp(signal_score)

    # SNR:
    # 0 dB is extremely poor; ~40 dB is excellent for our simulator.
    snr_component = row["snr_db"] / 40 * 100
    snr_component = clamp(snr_component)

    signal_score = (signal_score * 0.6) + (snr_component * 0.4)

    # Congestion:
    # Lower channel utilization is better.
    congestion_score = 100 - row["channel_utilization_pct"]
    congestion_score = clamp(congestion_score)

    # Reliability:
    # Lower retries and packet loss are better.
    retry_penalty = min(row["retry_rate_pct"] * 3.0, 100)
    packet_loss_penalty = min(row["packet_loss_pct"] * 8.0, 100)

    reliability_score = 100 - (
        retry_penalty * 0.65
        + packet_loss_penalty * 0.35
    )
    reliability_score = clamp(reliability_score)

    # Latency:
    # We treat 5 ms as excellent and 100+ ms as very poor.
    latency_score = 100 - ((row["latency_ms"] - 5) / 95 * 100)
    latency_score = clamp(latency_score)

    # Overall score.
    overall_score = (
        signal_score * 0.25
        + congestion_score * 0.30
        + reliability_score * 0.25
        + latency_score * 0.20
    )

    overall_score = round(clamp(overall_score), 2)

    if overall_score >= 80:
        status = "HEALTHY"
    elif overall_score >= 60:
        status = "DEGRADED"
    else:
        status = "CRITICAL"

    return HealthResult(
        signal_score=round(signal_score, 2),
        congestion_score=round(congestion_score, 2),
        reliability_score=round(reliability_score, 2),
        latency_score=round(latency_score, 2),
        overall_score=overall_score,
        status=status,
    )