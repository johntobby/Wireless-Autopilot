from __future__ import annotations

from typing import Literal

import pandas as pd


ChaosScenario = Literal[
    "NORMAL",
    "CHANNEL CONGESTION",
    "WEAK SIGNAL",
    "INTERFERENCE",
    "AP OVERLOAD",
    "ROAMING EVENT",
    "MIXED FAILURE",
]


def clamp(
    value: float,
    minimum: float,
    maximum: float,
) -> float:
    return max(
        minimum,
        min(value, maximum),
    )


def apply_chaos_scenario(
    row: pd.Series,
    scenario: ChaosScenario,
) -> pd.Series:
    """
    Inject a controlled wireless failure into one
    telemetry state.

    This is a software simulation, not a physical RF model.
    """

    result = row.copy()

    if scenario == "NORMAL":
        return result

    # ========================================================
    # CHANNEL CONGESTION
    # ========================================================

    if scenario == "CHANNEL CONGESTION":

        result["clients"] = int(
            result["clients"] + 25
        )

        result["channel_utilization_pct"] = clamp(
            result["channel_utilization_pct"] + 25,
            0,
            99,
        )

        result["retry_rate_pct"] = clamp(
            result["retry_rate_pct"] + 7,
            0,
            40,
        )

        result["packet_loss_pct"] = clamp(
            result["packet_loss_pct"] + 1.5,
            0,
            15,
        )

        result["throughput_mbps"] = max(
            3,
            result["throughput_mbps"] * 0.60,
        )

        result["latency_ms"] = (
            result["latency_ms"] + 15
        )

    # ========================================================
    # WEAK SIGNAL
    # ========================================================

    elif scenario == "WEAK SIGNAL":

        result["rssi_dbm"] = max(
            -90,
            result["rssi_dbm"] - 16,
        )

        result["snr_db"] = max(
            1,
            result["snr_db"] - 14,
        )

        result["mcs"] = max(
            0,
            result["mcs"] - 5,
        )

        result["retry_rate_pct"] = clamp(
            result["retry_rate_pct"] + 9,
            0,
            40,
        )

        result["packet_loss_pct"] = clamp(
            result["packet_loss_pct"] + 2,
            0,
            15,
        )

        result["throughput_mbps"] = max(
            2,
            result["throughput_mbps"] * 0.45,
        )

        result["latency_ms"] = (
            result["latency_ms"] + 18
        )

    # ========================================================
    # INTERFERENCE
    # ========================================================

    elif scenario == "INTERFERENCE":

        result["snr_db"] = max(
            2,
            result["snr_db"] - 18,
        )

        result["retry_rate_pct"] = clamp(
            result["retry_rate_pct"] + 11,
            0,
            40,
        )

        result["packet_loss_pct"] = clamp(
            result["packet_loss_pct"] + 3,
            0,
            15,
        )

        result["throughput_mbps"] = max(
            2,
            result["throughput_mbps"] * 0.50,
        )

        result["latency_ms"] = (
            result["latency_ms"] + 22
        )

    # ========================================================
    # AP OVERLOAD
    # ========================================================

    elif scenario == "AP OVERLOAD":

        result["clients"] = int(
            result["clients"] + 40
        )

        result["channel_utilization_pct"] = clamp(
            result["channel_utilization_pct"] + 30,
            0,
            99,
        )

        result["retry_rate_pct"] = clamp(
            result["retry_rate_pct"] + 10,
            0,
            40,
        )

        result["packet_loss_pct"] = clamp(
            result["packet_loss_pct"] + 2,
            0,
            15,
        )

        result["throughput_mbps"] = max(
            2,
            result["throughput_mbps"] * 0.40,
        )

        result["latency_ms"] = (
            result["latency_ms"] + 28
        )

    # ========================================================
    # ROAMING EVENT
    # ========================================================

    elif scenario == "ROAMING EVENT":

        result["rssi_dbm"] = max(
            -90,
            result["rssi_dbm"] - 10,
        )

        result["snr_db"] = max(
            3,
            result["snr_db"] - 7,
        )

        result["retry_rate_pct"] = clamp(
            result["retry_rate_pct"] + 6,
            0,
            40,
        )

        result["latency_ms"] += 12

        result["throughput_mbps"] = max(
            5,
            result["throughput_mbps"] * 0.72,
        )

    # ========================================================
    # MIXED FAILURE
    # ========================================================

    elif scenario == "MIXED FAILURE":

        result["clients"] = int(
            result["clients"] + 30
        )

        result["channel_utilization_pct"] = clamp(
            result["channel_utilization_pct"] + 25,
            0,
            99,
        )

        result["rssi_dbm"] = max(
            -90,
            result["rssi_dbm"] - 10,
        )

        result["snr_db"] = max(
            2,
            result["snr_db"] - 10,
        )

        result["retry_rate_pct"] = clamp(
            result["retry_rate_pct"] + 12,
            0,
            40,
        )

        result["packet_loss_pct"] = clamp(
            result["packet_loss_pct"] + 3,
            0,
            15,
        )

        result["throughput_mbps"] = max(
            2,
            result["throughput_mbps"] * 0.35,
        )

        result["latency_ms"] += 30

        result["mcs"] = max(
            0,
            result["mcs"] - 4,
        )

    else:
        raise ValueError(
            f"Unknown chaos scenario: {scenario}"
        )

    return result