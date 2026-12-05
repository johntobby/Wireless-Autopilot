from __future__ import annotations

from typing import Any

import pandas as pd

from app.analysis.breakpoint import find_breakpoint
from app.analysis.recovery import simulate_recovery
from app.autopilot import run_autopilot


def inspect_network(
    row: pd.Series,
) -> dict[str, Any]:
    """
    Inspect the current network state.
    """

    return {
        "throughput_mbps": float(
            row["throughput_mbps"]
        ),
        "latency_ms": float(
            row["latency_ms"]
        ),
        "clients": int(
            row["clients"]
        ),
        "rssi_dbm": float(
            row["rssi_dbm"]
        ),
        "snr_db": float(
            row["snr_db"]
        ),
        "channel_utilization_pct": float(
            row["channel_utilization_pct"]
        ),
        "retry_rate_pct": float(
            row["retry_rate_pct"]
        ),
        "packet_loss_pct": float(
            row["packet_loss_pct"]
        ),
    }


def diagnose_network(
    row: pd.Series,
) -> dict[str, Any]:
    """
    Run the complete Autopilot diagnosis.
    """

    return run_autopilot(
        row
    )


def find_network_breakpoint(
    row: pd.Series,
) -> dict[str, Any]:
    """
    Find the simulated minimum client load
    that causes critical degradation.
    """

    result = find_breakpoint(
        row,
        minimum_clients=int(
            row["clients"]
        ),
        maximum_clients=max(
            int(row["clients"]) + 100,
            int(row["clients"]) * 3,
        ),
    )

    return {
        "threshold_clients": result.threshold_clients,
        "health_score": result.health_score,
        "status": result.status,
        "throughput_mbps": result.throughput_mbps,
        "latency_ms": result.latency_ms,
        "utilization_pct": result.utilization_pct,
        "retry_rate_pct": result.retry_rate_pct,
        "iterations": result.iterations,
        "explanation": result.explanation,
    }


def simulate_recommended_fix(
    row: pd.Series,
) -> dict[str, Any]:
    """
    Diagnose the network and simulate the recommended fix.
    """

    diagnosis = run_autopilot(
        row
    )

    recommended = diagnosis[
        "recommended_action"
    ]

    # Extract primary cause for cause-aware recovery simulation
    root_causes = diagnosis.get("root_causes", [])
    primary_cause = root_causes[0]["name"] if root_causes else "Channel Congestion"

    if recommended is None:
        return {
            "status": "NO_ACTION",
            "message": "No remediation action available.",
        }

    recovery = simulate_recovery(
        row,
        recommended,
        primary_cause,
    )

    return {
        "status": recovery.recovery_status,
        "action": recovery.action,
        "before_health": recovery.before_health,
        "after_health": recovery.after_health,
        "health_improvement": recovery.health_improvement,
        "before_throughput": recovery.before_throughput,
        "after_throughput": recovery.after_throughput,
        "throughput_improvement_pct": (
            recovery.throughput_recovery_pct
        ),
        "before_latency": recovery.before_latency,
        "after_latency": recovery.after_latency,
        "latency_improvement_pct": (
            recovery.latency_improvement_pct
        ),
        "before_quality": recovery.before_quality,
        "after_quality": recovery.after_quality,
        "quality_improvement": recovery.quality_improvement,
    }