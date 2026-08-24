from __future__ import annotations

from typing import Any


def calculate_confidence(result: dict[str, Any]) -> float:
    """
    Calculate a deterministic confidence score for the
    selected diagnosis.

    This is a prototype confidence indicator, not a
    calibrated statistical probability.
    """

    health = result["health"]
    anomaly = result["anomaly"]
    causes = result["root_causes"]

    if not causes:
        return 0.0

    primary = causes[0]["score"]

    secondary = (
        causes[1]["score"]
        if len(causes) > 1
        else 0.0
    )

    anomaly_support = (
        100.0 if anomaly["is_anomaly"] else 40.0
    )

    # Stronger separation between primary and secondary
    # cause increases confidence.
    separation = max(primary - secondary, 0.0)

    confidence = (
        primary * 0.45
        + anomaly_support * 0.25
        + separation * 0.15
        + health["overall_score"] * 0.15
    )

    return round(
        min(max(confidence, 0.0), 100.0),
        2,
    )