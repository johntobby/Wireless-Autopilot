from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from app.analysis.health import calculate_health
from app.analysis.optimizer import simulate_action


@dataclass
class RecoveryResult:
    action: str

    before_throughput: float
    after_throughput: float

    before_latency: float
    after_latency: float

    before_quality: float
    after_quality: float

    before_health: float
    after_health: float

    throughput_recovery_pct: float
    latency_improvement_pct: float
    quality_improvement: float
    health_improvement: float

    recovery_status: str
    explanation: str


def simulate_recovery(
    failed_row: pd.Series,
    recommended_action: dict,
    primary_cause: str = "Channel Congestion",
) -> RecoveryResult:
    """
    Simulate the selected remediation action and compare
    the failed state against the resulting state.

    This is a software-model estimate, not a measured RF result.
    """

    action_category = recommended_action.get(
        "action_category"
    )

    if not action_category:
        raise ValueError(
            "Recommended action is missing "
            "'action_category'."
        )

    # ========================================================
    # FAILED STATE
    # ========================================================

    before_health_result = calculate_health(
        failed_row
    )

    before_throughput = float(
        failed_row["throughput_mbps"]
    )

    before_latency = float(
        failed_row["latency_ms"]
    )

    before_quality = float(
        failed_row["quality_score"]
    )

    before_health = float(
        before_health_result.overall_score
    )

    # ========================================================
    # SIMULATE FIX
    # ========================================================

    simulated = simulate_action(
        failed_row,
        action_category,
        primary_cause,
    )

    after_throughput = float(
        simulated.predicted_throughput
    )

    after_latency = float(
        simulated.predicted_latency
    )

    after_quality = float(
        simulated.predicted_quality
    )

    # ========================================================
    # SIMULATED POST-FIX STATE
    # ========================================================
    #
    # Apply the action's telemetry-mechanism deltas BEFORE
    # recalculating health, so the health engine sees a
    # physically consistent post-fix state (e.g., roaming
    # actually improves RSSI/SNR, a channel change actually
    # reduces utilization). Outcome metrics are applied after
    # the mechanism so the modeled mechanism remains the source.

    before_rssi = float(failed_row["rssi_dbm"])
    before_snr = float(failed_row["snr_db"])
    before_util = float(failed_row["channel_utilization_pct"])
    before_clients = int(failed_row["clients"])
    before_retry = float(failed_row["retry_rate_pct"])
    before_loss = float(failed_row["packet_loss_pct"])

    after_row = failed_row.copy()

    if simulated.rssi_delta_db:
        after_row["rssi_dbm"] = max(
            -90.0,
            min(-45.0, before_rssi + simulated.rssi_delta_db),
        )

    if simulated.snr_delta_db:
        after_row["snr_db"] = min(
            45.0,
            max(1.0, before_snr + simulated.snr_delta_db),
        )

    if simulated.utilization_delta_pct:
        after_row["channel_utilization_pct"] = max(
            5.0,
            min(
                99.0,
                before_util + simulated.utilization_delta_pct,
            ),
        )

    if simulated.clients_delta:
        after_row["clients"] = max(
            1,
            before_clients + simulated.clients_delta,
        )

    if simulated.retry_delta_pct:
        after_row["retry_rate_pct"] = max(
            0.0,
            min(40.0, before_retry + simulated.retry_delta_pct),
        )

    if simulated.packet_loss_delta_pct:
        after_row["packet_loss_pct"] = max(
            0.0,
            min(15.0, before_loss + simulated.packet_loss_delta_pct),
        )

    # Outcome metrics from the what-if model.
    after_row["throughput_mbps"] = (
        after_throughput
    )

    after_row["latency_ms"] = (
        after_latency
    )

    after_row["quality_score"] = (
        after_quality
    )

    after_health_result = calculate_health(
        after_row
    )

    after_health = float(
        after_health_result.overall_score
    )

    # ========================================================
    # RECOVERY METRICS
    # ========================================================

    throughput_recovery_pct = (
        (
            after_throughput
            - before_throughput
        )
        / max(before_throughput, 1.0)
    ) * 100

    latency_improvement_pct = (
        (
            before_latency
            - after_latency
        )
        / max(before_latency, 1.0)
    ) * 100

    quality_improvement = (
        after_quality
        - before_quality
    )

    health_improvement = (
        after_health
        - before_health
    )

    # ========================================================
    # RECOVERY CLASSIFICATION
    # ========================================================

    if (
        health_improvement >= 15
        and (throughput_recovery_pct > 0 or latency_improvement_pct > 0)
    ):
        recovery_status = "STRONG RECOVERY"

    elif (
        health_improvement > 5
        and (throughput_recovery_pct > 0 or latency_improvement_pct > 0 or quality_improvement > 0)
    ):
        recovery_status = "PARTIAL RECOVERY"

    else:
        recovery_status = "NO MEANINGFUL RECOVERY"

    # ========================================================
    # EXPLANATION
    # ========================================================

    explanation = (
        "Recovery was evaluated by applying the selected "
        "remediation in the software model and recalculating "
        "network health from the simulated post-fix state. "
        "These results are modeled estimates and require "
        "validation using real wireless measurements."
    )

    return RecoveryResult(
        action=simulated.action,

        before_throughput=round(
            before_throughput,
            2,
        ),

        after_throughput=round(
            after_throughput,
            2,
        ),

        before_latency=round(
            before_latency,
            2,
        ),

        after_latency=round(
            after_latency,
            2,
        ),

        before_quality=round(
            before_quality,
            2,
        ),

        after_quality=round(
            after_quality,
            2,
        ),

        before_health=round(
            before_health,
            2,
        ),

        after_health=round(
            after_health,
            2,
        ),

        throughput_recovery_pct=round(
            throughput_recovery_pct,
            2,
        ),

        latency_improvement_pct=round(
            latency_improvement_pct,
            2,
        ),

        quality_improvement=round(
            quality_improvement,
            2,
        ),

        health_improvement=round(
            health_improvement,
            2,
        ),

        recovery_status=recovery_status,

        explanation=explanation,
    )