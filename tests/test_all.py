from __future__ import annotations

import pandas as pd

from app.analysis.breakpoint import find_breakpoint
from app.analysis.predictive import analyze_trajectory
from app.analysis.recovery import simulate_recovery
from app.analysis.root_cause import analyze_root_cause
from app.autopilot import run_autopilot
from app.data.chaos import apply_chaos_scenario
from app.data.timeline import build_timeline


def main() -> None:

    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    assert not telemetry.empty

    row = telemetry.sort_values(
        "quality_score",
        ascending=True,
    ).iloc[0]

    # --------------------------------------------------------
    # AUTOPILOT
    # --------------------------------------------------------

    result = run_autopilot(
        row
    )

    assert "health" in result
    assert "anomaly" in result
    assert "root_causes" in result
    assert "candidate_actions" in result
    assert "recommended_action" in result
    assert "confidence" in result

    # --------------------------------------------------------
    # ROOT CAUSE
    # --------------------------------------------------------

    causes = analyze_root_cause(
        row
    )

    assert len(causes) > 0

    # --------------------------------------------------------
    # TIMELINE
    # --------------------------------------------------------

    timeline = build_timeline(
        telemetry
    )

    assert len(timeline) > 1

    # --------------------------------------------------------
    # PREDICTION
    # --------------------------------------------------------

    prediction = analyze_trajectory(
        timeline
    )

    assert "trends" in prediction
    assert "failure_prediction" in prediction

    # --------------------------------------------------------
    # BREAKPOINT
    # --------------------------------------------------------

    breakpoint_result = find_breakpoint(
        row,
        minimum_clients=int(
            row["clients"]
        ) + 1,
        maximum_clients=max(
            int(row["clients"]) + 100,
            int(row["clients"]) * 3,
        ),
    )

    assert (
        breakpoint_result.threshold_clients
        > int(row["clients"])
    )

    # --------------------------------------------------------
    # RECOVERY
    # --------------------------------------------------------

    recommended = result[
        "recommended_action"
    ]

    if recommended:

        recovery = simulate_recovery(
            row,
            recommended,
        )

        assert recovery.after_throughput >= 0
        assert recovery.after_latency >= 0

    # --------------------------------------------------------
    # CHAOS
    # --------------------------------------------------------

    failed_row = apply_chaos_scenario(
        row,
        "AP OVERLOAD",
    )

    assert (
        failed_row["throughput_mbps"]
        < row["throughput_mbps"]
    )

    print("=" * 70)
    print(
        "ALL WIRELESS AUTOPILOT TESTS PASSED"
    )
    print("=" * 70)


if __name__ == "__main__":
    main()