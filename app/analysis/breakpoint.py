from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from app.analysis.health import calculate_health
from app.data.chaos import clamp


@dataclass
class BreakpointResult:
    threshold_clients: int
    health_score: float
    status: str
    throughput_mbps: float
    latency_ms: float
    utilization_pct: float
    retry_rate_pct: float
    iterations: int
    explanation: str
    current_clients: int


def simulate_client_load(
    row: pd.Series,
    clients: int,
) -> pd.Series:
    """
    Simulate the network under a specified client load.

    This is a controlled software model, not a physical
    wireless testbed.
    """

    result = row.copy()

    base_clients = max(
        int(row["clients"]),
        1,
    )

    delta_clients = max(
        0,
        clients - base_clients,
    )

    result["clients"] = clients

    result["channel_utilization_pct"] = clamp(
        float(row["channel_utilization_pct"])
        + delta_clients * 1.05,
        0,
        99,
    )

    result["retry_rate_pct"] = clamp(
        float(row["retry_rate_pct"])
        + delta_clients * 0.24,
        0,
        40,
    )

    result["packet_loss_pct"] = clamp(
        float(row["packet_loss_pct"])
        + delta_clients * 0.035,
        0,
        15,
    )

    contention_factor = max(
        0.12,
        1 - delta_clients * 0.018,
    )

    result["throughput_mbps"] = max(
        1,
        float(row["throughput_mbps"])
        * contention_factor,
    )

    result["latency_ms"] = (
        float(row["latency_ms"])
        + delta_clients * 0.28
    )

    return result


def is_critical(
    row: pd.Series,
) -> bool:
    health = calculate_health(row)

    return (
        health.status == "CRITICAL"
        or health.overall_score < 40
        or row["channel_utilization_pct"] >= 90
        or row["retry_rate_pct"] >= 12
        or row["latency_ms"] >= 45
    )


def find_breakpoint(
    row: pd.Series,
    *,
    minimum_clients: int | None = None,
    maximum_clients: int | None = None,
) -> BreakpointResult:
    """
    Find the minimum client count ABOVE the current load
    that causes critical degradation.

    If the current state is already critical, the search starts
    from current_clients + 1 so the result represents an
    additional-load threshold.
    """

    current_clients = int(row["clients"])

    if minimum_clients is None:
        minimum_clients = current_clients + 1
    else:
        minimum_clients = max(
            minimum_clients,
            current_clients + 1,
        )

    if maximum_clients is None:
        maximum_clients = max(
            current_clients + 100,
            current_clients * 3,
        )

    low = minimum_clients
    high = maximum_clients

    # Check whether any higher load becomes critical.
    upper_test = simulate_client_load(
        row,
        high,
    )

    if not is_critical(upper_test):
        health = calculate_health(
            upper_test
        )

        return BreakpointResult(
            threshold_clients=high,
            health_score=round(
                health.overall_score,
                2,
            ),
            status=health.status,
            throughput_mbps=round(
                float(
                    upper_test["throughput_mbps"]
                ),
                2,
            ),
            latency_ms=round(
                float(
                    upper_test["latency_ms"]
                ),
                2,
            ),
            utilization_pct=round(
                float(
                    upper_test[
                        "channel_utilization_pct"
                    ]
                ),
                2,
            ),
            retry_rate_pct=round(
                float(
                    upper_test[
                        "retry_rate_pct"
                    ]
                ),
                2,
            ),
            iterations=0,
            explanation=(
                "No critical threshold was reached within "
                "the tested client-load range."
            ),
            current_clients=current_clients,
        )

    iterations = 0

    while low < high:
        iterations += 1

        mid = (low + high) // 2

        test_row = simulate_client_load(
            row,
            mid,
        )

        if is_critical(test_row):
            high = mid
        else:
            low = mid + 1

    threshold_row = simulate_client_load(
        row,
        low,
    )

    health = calculate_health(
        threshold_row
    )

    return BreakpointResult(
        threshold_clients=low,
        health_score=round(
            health.overall_score,
            2,
        ),
        status=health.status,
        throughput_mbps=round(
            float(
                threshold_row["throughput_mbps"]
            ),
            2,
        ),
        latency_ms=round(
            float(
                threshold_row["latency_ms"]
            ),
            2,
        ),
        utilization_pct=round(
            float(
                threshold_row[
                    "channel_utilization_pct"
                ]
            ),
            2,
        ),
        retry_rate_pct=round(
            float(
                threshold_row[
                    "retry_rate_pct"
                ]
            ),
            2,
        ),
        iterations=iterations,
        explanation=(
            "The system searched for the minimum client "
            "load above the current state that crosses "
            "the configured critical-degradation boundary."
        ),
        current_clients=current_clients,
    )