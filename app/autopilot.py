from __future__ import annotations

from typing import Any

import pandas as pd

from app.analysis.confidence import calculate_confidence
from app.analysis.health import calculate_health
from app.analysis.optimizer import find_best_action
from app.analysis.predictive import analyze_trajectory
from app.analysis.root_cause import analyze_root_cause
from app.models.anomaly import (
    detect_anomalies,
    load_anomaly_model,
)


REQUIRED_FIELDS = [
    "band", "channel", "bandwidth_mhz", "clients",
    "rssi_dbm", "noise_floor_dbm", "snr_db",
    "channel_utilization_pct", "retry_rate_pct",
    "packet_loss_pct", "mcs", "throughput_mbps",
    "latency_ms", "quality_score",
]


def _validate_telemetry_row(row: pd.Series) -> None:
    """Validate that the telemetry row has all required fields."""
    missing = [f for f in REQUIRED_FIELDS if f not in row.index]
    if missing:
        raise ValueError(f"Telemetry row missing required fields: {missing}")


def run_autopilot(row: pd.Series) -> dict[str, Any]:
    """
    Run the current-state Wireless Autopilot.

    Pipeline:
        Telemetry
        -> Health Analysis
        -> Anomaly Detection
        -> Root Cause Analysis
        -> Cause-Aware Optimization
        -> Diagnostic Confidence
    """

    # =========================================================
    # INPUT VALIDATION
    # =========================================================

    _validate_telemetry_row(row)

    # =========================================================
    # 1. HEALTH ANALYSIS
    # =========================================================

    health = calculate_health(row)

    # =========================================================
    # 2. ANOMALY DETECTION
    # =========================================================

    model = load_anomaly_model()

    single_row = pd.DataFrame([row])

    anomaly_result = detect_anomalies(
        single_row,
        model,
    ).iloc[0]

    # =========================================================
    # 3. ROOT CAUSE ANALYSIS
    # =========================================================

    causes = analyze_root_cause(row)

    root_causes = [
        {
            "name": cause.name,
            "score": cause.score,
            "evidence": cause.evidence,
        }
        for cause in causes
    ]

    # =========================================================
    # 4. CAUSE-AWARE OPTIMIZATION
    # =========================================================

    actions = find_best_action(
        row,
        root_causes=root_causes,
    )

    best_action = actions[0] if actions else None

    # =========================================================
    # 5. STRUCTURED DIAGNOSTIC RESULT
    # =========================================================

    diagnostic_result: dict[str, Any] = {
        "health": {
            "signal_score": health.signal_score,
            "congestion_score": health.congestion_score,
            "reliability_score": health.reliability_score,
            "latency_score": health.latency_score,
            "overall_score": health.overall_score,
            "status": health.status,
        },
        "anomaly": {
            "is_anomaly": bool(
                anomaly_result["is_anomaly"]
            ),
            "anomaly_score": float(
                anomaly_result["anomaly_score"]
            ),
        },
        "root_causes": root_causes,
    }

    # =========================================================
    # 6. DETERMINISTIC CONFIDENCE
    # =========================================================

    confidence = calculate_confidence(
        diagnostic_result
    )

    # =========================================================
    # 7. RETURN CURRENT-STATE AUTOPILOT RESULT
    # =========================================================

    return {
        "telemetry": row.to_dict(),

        "health": diagnostic_result["health"],

        "anomaly": diagnostic_result["anomaly"],

        "root_causes": root_causes,

        "candidate_actions": [
            {
                "action": action.action,
                "predicted_throughput": (
                    action.predicted_throughput
                ),
                "predicted_latency": (
                    action.predicted_latency
                ),
                "predicted_quality": (
                    action.predicted_quality
                ),
                "improvement": action.improvement,
                "relevance_score": (
                    action.relevance_score
                ),
                "rationale": action.rationale,
                "action_category": (
                    action.action_category
                ),
            }
            for action in actions
        ],

        "recommended_action": (
            {
                "action": best_action.action,
                "predicted_throughput": (
                    best_action.predicted_throughput
                ),
                "predicted_latency": (
                    best_action.predicted_latency
                ),
                "predicted_quality": (
                    best_action.predicted_quality
                ),
                "improvement": (
                    best_action.improvement
                ),
                "relevance_score": (
                    best_action.relevance_score
                ),
                "rationale": (
                    best_action.rationale
                ),
                "action_category": (
                    best_action.action_category
                ),
            }
            if best_action is not None
            else None
        ),

        "confidence": confidence,
    }


def run_predictive_autopilot(
    timeline: pd.DataFrame,
) -> dict[str, Any]:
    """
    Run the predictive Wireless Autopilot.

    Analyzes the evolution of wireless telemetry over time
    and estimates degradation/failure risk.

    Pipeline:
        Time-Series Telemetry
        -> Trend Analysis
        -> Failure Risk
        -> Prediction Report
    """

    if not isinstance(timeline, pd.DataFrame):
        raise TypeError(
            "timeline must be a pandas DataFrame."
        )

    if timeline.empty:
        raise ValueError(
            "Timeline cannot be empty."
        )

    # =========================================================
    # 1. ANALYZE TRAJECTORY
    # =========================================================

    predictive_analysis = analyze_trajectory(
        timeline
    )

    # =========================================================
    # 2. LATEST NETWORK STATE
    # =========================================================

    latest_state = timeline.iloc[-1].to_dict()

    # =========================================================
    # 3. INITIAL NETWORK STATE
    # =========================================================

    initial_state = timeline.iloc[0].to_dict()

    # =========================================================
    # 4. RETURN PREDICTIVE RESULT
    # =========================================================

    return {
        "predictive_analysis": predictive_analysis,

        "initial_state": initial_state,

        "latest_state": latest_state,

        "observations": len(timeline),
    }