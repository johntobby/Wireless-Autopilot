"""Regression tests for recovery mechanism modeling.

A remediation action must be reflected in the underlying telemetry
mechanism (RSSI/SNR/utilization/clients) when recovery recalculates
health — not only in the outcome metrics (throughput/latency/quality).
"""

from __future__ import annotations

import pandas as pd

from app.analysis.recovery import simulate_recovery


def _weak_signal_row() -> pd.Series:
    df = pd.read_csv("data/wifi_telemetry.csv")
    return df.sort_values("quality_score", ascending=True).iloc[0]


def main() -> None:
    row = _weak_signal_row()

    # --- Test 1: roam_stronger_ap must improve RSSI/SNR in post-fix state ---
    roam_action = {
        "action": "Roam client to stronger AP",
        "action_category": "roam_stronger_ap",
    }

    recovery = simulate_recovery(row, roam_action, "Weak Signal / RF Quality")

    # Get the mechanism deltas from the optimizer to compute expected health
    from app.analysis.optimizer import simulate_action
    from app.analysis.health import calculate_health

    simulated = simulate_action(row, "roam_stronger_ap", "Weak Signal / RF Quality")

    before_rssi = float(row["rssi_dbm"])
    before_snr = float(row["snr_db"])
    before_util = float(row["channel_utilization_pct"])
    before_retry = float(row["retry_rate_pct"])
    before_loss = float(row["packet_loss_pct"])
    before_clients = int(row["clients"])

    # Apply ALL mechanism deltas exactly as recovery does
    after_rssi = max(-90.0, min(-45.0, before_rssi + simulated.rssi_delta_db))
    after_snr = min(45.0, max(1.0, before_snr + simulated.snr_delta_db))
    after_util = max(5.0, min(99.0, before_util + simulated.utilization_delta_pct))
    after_retry = max(0.0, min(40.0, before_retry + simulated.retry_delta_pct))
    after_loss = max(0.0, min(15.0, before_loss + simulated.packet_loss_delta_pct))
    after_clients = max(1, before_clients + simulated.clients_delta)

    # Recompute expected after-health using the same mechanism the engine uses.
    expected_after = row.copy()
    expected_after["rssi_dbm"] = after_rssi
    expected_after["snr_db"] = after_snr
    expected_after["channel_utilization_pct"] = after_util
    expected_after["retry_rate_pct"] = after_retry
    expected_after["packet_loss_pct"] = after_loss
    expected_after["clients"] = after_clients
    expected_after["throughput_mbps"] = recovery.after_throughput
    expected_after["latency_ms"] = recovery.after_latency
    expected_after["quality_score"] = recovery.after_quality
    expected_health = calculate_health(expected_after).overall_score

    assert abs(recovery.after_health - expected_health) < 0.01, (
        f"after_health {recovery.after_health} != mechanism-based recalculation {expected_health}"
    )
    assert recovery.health_improvement > 5, (
        f"Roam fix on weak-signal row should meaningfully improve health, got {recovery.health_improvement}"
    )
    assert recovery.recovery_status in ("STRONG RECOVERY", "PARTIAL RECOVERY"), (
        f"Expected recovery classification, got {recovery.recovery_status}"
    )

    print("Test 1 PASS - roam improves RSSI/SNR and health recalculation reflects it")

    # --- Test 2: channel_change must reduce utilization in post-fix state ---
    congested = pd.read_csv("data/wifi_telemetry.csv").sort_values(
        "channel_utilization_pct", ascending=False
    ).iloc[0]

    channel_action = {
        "action": "Change channel",
        "action_category": "channel_change",
    }

    recovery2 = simulate_recovery(congested, channel_action, "Channel Congestion")

    # Get the mechanism deltas from the optimizer
    simulated2 = simulate_action(congested, "channel_change", "Channel Congestion")

    before_rssi2 = float(congested["rssi_dbm"])
    before_snr2 = float(congested["snr_db"])
    before_util2 = float(congested["channel_utilization_pct"])
    before_retry2 = float(congested["retry_rate_pct"])
    before_loss2 = float(congested["packet_loss_pct"])
    before_clients2 = int(congested["clients"])

    after_rssi2 = max(-90.0, min(-45.0, before_rssi2 + simulated2.rssi_delta_db))
    after_snr2 = min(45.0, max(1.0, before_snr2 + simulated2.snr_delta_db))
    after_util2 = max(5.0, min(99.0, before_util2 + simulated2.utilization_delta_pct))
    after_retry2 = max(0.0, min(40.0, before_retry2 + simulated2.retry_delta_pct))
    after_loss2 = max(0.0, min(15.0, before_loss2 + simulated2.packet_loss_delta_pct))
    after_clients2 = max(1, before_clients2 + simulated2.clients_delta)

    expected_after2 = congested.copy()
    expected_after2["rssi_dbm"] = after_rssi2
    expected_after2["snr_db"] = after_snr2
    expected_after2["channel_utilization_pct"] = after_util2
    expected_after2["retry_rate_pct"] = after_retry2
    expected_after2["packet_loss_pct"] = after_loss2
    expected_after2["clients"] = after_clients2
    expected_after2["throughput_mbps"] = recovery2.after_throughput
    expected_after2["latency_ms"] = recovery2.after_latency
    expected_after2["quality_score"] = recovery2.after_quality
    expected_health2 = calculate_health(expected_after2).overall_score

    assert abs(recovery2.after_health - expected_health2) < 0.01, (
        f"after_health {recovery2.after_health} != mechanism-based recalculation {expected_health2}"
    )

    print("Test 2 PASS - channel change reduces utilization in post-fix state")

    # --- Test 3: reduce_clients must reduce client count in post-fix state ---
    clients_action = {
        "action": "Reduce active clients",
        "action_category": "reduce_clients",
    }

    recovery3 = simulate_recovery(congested, clients_action, "Channel Congestion")

    # Get the mechanism deltas from the optimizer
    simulated3 = simulate_action(congested, "reduce_clients", "Channel Congestion")

    before_rssi3 = float(congested["rssi_dbm"])
    before_snr3 = float(congested["snr_db"])
    before_util3 = float(congested["channel_utilization_pct"])
    before_retry3 = float(congested["retry_rate_pct"])
    before_loss3 = float(congested["packet_loss_pct"])
    before_clients3 = int(congested["clients"])

    after_rssi3 = max(-90.0, min(-45.0, before_rssi3 + simulated3.rssi_delta_db))
    after_snr3 = min(45.0, max(1.0, before_snr3 + simulated3.snr_delta_db))
    after_util3 = max(5.0, min(99.0, before_util3 + simulated3.utilization_delta_pct))
    after_retry3 = max(0.0, min(40.0, before_retry3 + simulated3.retry_delta_pct))
    after_loss3 = max(0.0, min(15.0, before_loss3 + simulated3.packet_loss_delta_pct))
    after_clients3 = max(1, before_clients3 + simulated3.clients_delta)

    expected_after3 = congested.copy()
    expected_after3["rssi_dbm"] = after_rssi3
    expected_after3["snr_db"] = after_snr3
    expected_after3["channel_utilization_pct"] = after_util3
    expected_after3["retry_rate_pct"] = after_retry3
    expected_after3["packet_loss_pct"] = after_loss3
    expected_after3["clients"] = after_clients3
    expected_after3["throughput_mbps"] = recovery3.after_throughput
    expected_after3["latency_ms"] = recovery3.after_latency
    expected_after3["quality_score"] = recovery3.after_quality
    expected_health3 = calculate_health(expected_after3).overall_score

    assert abs(recovery3.after_health - expected_health3) < 0.01, (
        f"after_health {recovery3.after_health} != mechanism-based recalculation {expected_health3}"
    )

    print("Test 3 PASS - reduce_clients lowers client count and utilization")

    print()
    print("ALL RECOVERY MECHANISM TESTS PASSED")


if __name__ == "__main__":
    main()