from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class Cause:
    name: str
    score: float
    evidence: list[str]


def clamp(
    value: float,
    minimum: float = 0.0,
    maximum: float = 100.0,
) -> float:
    return max(minimum, min(value, maximum))


def analyze_root_cause(row: pd.Series) -> list[Cause]:
    """
    Estimate probable wireless root causes using
    interpretable weighted evidence.

    Scores are relative confidence indicators for
    this software prototype, not statistical probabilities.
    """

    causes: list[Cause] = []

    # =========================================================
    # CHANNEL CONGESTION
    # =========================================================

    congestion = 0.0
    congestion_evidence: list[str] = []

    utilization = float(row["channel_utilization_pct"])
    clients = float(row["clients"])
    retries = float(row["retry_rate_pct"])

    if utilization >= 90:
        congestion += 42
        congestion_evidence.append(
            f"Very high channel utilization ({utilization:.1f}%)."
        )
    elif utilization >= 80:
        congestion += 34
        congestion_evidence.append(
            f"High channel utilization ({utilization:.1f}%)."
        )
    elif utilization >= 65:
        congestion += 22
        congestion_evidence.append(
            f"Elevated channel utilization ({utilization:.1f}%)."
        )

    if clients >= 50:
        congestion += 30
        congestion_evidence.append(
            f"Very high client density ({int(clients)} clients)."
        )
    elif clients >= 35:
        congestion += 22
        congestion_evidence.append(
            f"High client density ({int(clients)} clients)."
        )
    elif clients >= 25:
        congestion += 12
        congestion_evidence.append(
            f"Moderate client density ({int(clients)} clients)."
        )

    if retries >= 12:
        congestion += 20
        congestion_evidence.append(
            f"High retry activity ({retries:.1f}%)."
        )
    elif retries >= 7:
        congestion += 12
        congestion_evidence.append(
            f"Elevated retry activity ({retries:.1f}%)."
        )

    congestion = clamp(congestion)

    causes.append(
        Cause(
            name="Channel Congestion",
            score=round(congestion, 2),
            evidence=congestion_evidence,
        )
    )

    # =========================================================
    # WEAK SIGNAL / RF QUALITY
    # =========================================================

    rf_quality = 0.0
    rf_evidence: list[str] = []

    rssi = float(row["rssi_dbm"])
    snr = float(row["snr_db"])
    mcs = float(row["mcs"])

    if rssi <= -82:
        rf_quality += 38
        rf_evidence.append(
            f"Very weak RSSI ({rssi:.1f} dBm)."
        )
    elif rssi <= -75:
        rf_quality += 28
        rf_evidence.append(
            f"Weak RSSI ({rssi:.1f} dBm)."
        )
    elif rssi <= -68:
        rf_quality += 14
        rf_evidence.append(
            f"Reduced RSSI ({rssi:.1f} dBm)."
        )

    if snr <= 5:
        rf_quality += 38
        rf_evidence.append(
            f"Very poor SNR ({snr:.1f} dB)."
        )
    elif snr <= 12:
        rf_quality += 27
        rf_evidence.append(
            f"Poor SNR ({snr:.1f} dB)."
        )
    elif snr <= 18:
        rf_quality += 15
        rf_evidence.append(
            f"Reduced SNR ({snr:.1f} dB)."
        )

    if mcs <= 3:
        rf_quality += 22
        rf_evidence.append(
            f"Very low MCS ({mcs:.1f})."
        )
    elif mcs <= 5:
        rf_quality += 12
        rf_evidence.append(
            f"Reduced MCS ({mcs:.1f})."
        )

    rf_quality = clamp(rf_quality)

    causes.append(
        Cause(
            name="Weak Signal / RF Quality",
            score=round(rf_quality, 2),
            evidence=rf_evidence,
        )
    )

    # =========================================================
    # TRANSMISSION RELIABILITY
    # =========================================================

    reliability = 0.0
    reliability_evidence: list[str] = []

    packet_loss = float(row["packet_loss_pct"])

    if retries >= 15:
        reliability += 46
        reliability_evidence.append(
            f"Very high retry rate ({retries:.1f}%)."
        )
    elif retries >= 10:
        reliability += 36
        reliability_evidence.append(
            f"High retry rate ({retries:.1f}%)."
        )
    elif retries >= 7:
        reliability += 22
        reliability_evidence.append(
            f"Elevated retry rate ({retries:.1f}%)."
        )

    if packet_loss >= 3:
        reliability += 42
        reliability_evidence.append(
            f"High packet loss ({packet_loss:.1f}%)."
        )
    elif packet_loss >= 1.5:
        reliability += 28
        reliability_evidence.append(
            f"Elevated packet loss ({packet_loss:.1f}%)."
        )
    elif packet_loss >= 0.5:
        reliability += 12
        reliability_evidence.append(
            f"Non-trivial packet loss ({packet_loss:.1f}%)."
        )

    reliability = clamp(reliability)

    causes.append(
        Cause(
            name="Transmission Reliability",
            score=round(reliability, 2),
            evidence=reliability_evidence,
        )
    )

    # =========================================================
    # LATENCY / QUEUEING
    # =========================================================

    latency_cause = 0.0
    latency_evidence: list[str] = []

    latency = float(row["latency_ms"])

    if latency >= 45:
        latency_cause += 50
        latency_evidence.append(
            f"Very high latency ({latency:.1f} ms)."
        )
    elif latency >= 35:
        latency_cause += 36
        latency_evidence.append(
            f"High latency ({latency:.1f} ms)."
        )
    elif latency >= 25:
        latency_cause += 22
        latency_evidence.append(
            f"Elevated latency ({latency:.1f} ms)."
        )

    if utilization >= 75:
        latency_cause += 18
        latency_evidence.append(
            "High channel utilization may increase queueing delay."
        )

    latency_cause = clamp(latency_cause)

    causes.append(
        Cause(
            name="Latency / Queueing",
            score=round(latency_cause, 2),
            evidence=latency_evidence,
        )
    )

    return sorted(
        causes,
        key=lambda cause: cause.score,
        reverse=True,
    )