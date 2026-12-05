from __future__ import annotations

import pandas as pd

from app.analysis.breakpoint import find_breakpoint
from app.analysis.predictive import analyze_trajectory
from app.analysis.recovery import simulate_recovery
from app.analysis.root_cause import analyze_root_cause
from app.autopilot import run_autopilot
from app.data.chaos import apply_chaos_scenario
from app.data.timeline import build_timeline
from app.analysis.health import calculate_health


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

    # Verify timeline has expected columns for degradation analysis
    expected_timeline_cols = [
        "step", "clients", "rssi_dbm", "snr_db",
        "channel_utilization_pct", "retry_rate_pct",
        "packet_loss_pct", "throughput_mbps", "latency_ms", "mcs"
    ]
    for col in expected_timeline_cols:
        assert col in timeline.columns, f"Missing timeline column: {col}"

    # Verify degradation progression
    assert timeline["channel_utilization_pct"].iloc[-1] > timeline["channel_utilization_pct"].iloc[0]
    assert timeline["retry_rate_pct"].iloc[-1] > timeline["retry_rate_pct"].iloc[0]
    assert timeline["throughput_mbps"].iloc[-1] < timeline["throughput_mbps"].iloc[0]
    assert timeline["latency_ms"].iloc[-1] > timeline["latency_ms"].iloc[0]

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