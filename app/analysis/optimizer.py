from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class SimulationResult:
    action: str
    predicted_throughput: float
    predicted_latency: float
    predicted_quality: float
    improvement: float
    relevance_score: float
    rationale: str
    action_category: str
    # Telemetry-mechanism deltas produced by this action. These describe
    # HOW the action works (e.g., roaming improves RSSI/SNR), so the
    # recovery engine can recalculate health from a physically
    # consistent post-fix state. Deltas are absolute adjustments.
    rssi_delta_db: float = 0.0
    snr_delta_db: float = 0.0
    utilization_delta_pct: float = 0.0
    clients_delta: int = 0
    retry_delta_pct: float = 0.0
    packet_loss_delta_pct: float = 0.0


def _channel_for_band(band: str, current_channel: int) -> int:
    """Return a sensible alternate channel for the given band."""
    if band == "2.4":
        # 2.4 GHz: channels 1, 6, 11
        alternatives = [1, 6, 11]
    elif band == "5":
        # 5 GHz: common non-DFS channels
        alternatives = [36, 44, 48, 149, 157, 161]
    else:
        # 6 GHz: common channels
        alternatives = [5, 21, 37, 53, 69, 85]

    # Pick the alternative farthest from current channel
    return max(alternatives, key=lambda c: abs(c - current_channel))


def _calculate_relevance(
    action_category: str,
    primary_cause: str,
    row: pd.Series,
) -> float:
    """
    Calculate dynamic relevance score based on root cause and telemetry.

    Higher relevance when action directly addresses the primary cause.
    """
    cause = primary_cause.lower()

    # Base relevance by cause-action match
    if "channel congestion" in cause:
        base = {
            "channel_change": 90,
            "reduce_clients": 85,
            "reduce_bandwidth": 60,
            "roam_stronger_ap": 30,
            "improve_position": 25,
        }
    elif "weak signal" in cause or "rf quality" in cause:
        base = {
            "roam_stronger_ap": 95,
            "improve_position": 90,
            "channel_change": 50,
            "reduce_bandwidth": 40,
            "reduce_clients": 20,
        }
    elif "transmission reliability" in cause:
        base = {
            "roam_stronger_ap": 85,
            "channel_change": 80,
            "reduce_clients": 70,
            "reduce_bandwidth": 40,
            "improve_position": 60,
        }
    elif "latency" in cause or "queueing" in cause:
        base = {
            "reduce_clients": 85,
            "channel_change": 75,
            "reduce_bandwidth": 60,
            "roam_stronger_ap": 40,
            "improve_position": 35,
        }
    else:
        base = {
            "channel_change": 55,
            "reduce_clients": 50,
            "reduce_bandwidth": 40,
            "roam_stronger_ap": 45,
            "improve_position": 40,
        }

    relevance = base.get(action_category, 30.0)

    # Adjust based on telemetry context
    if action_category == "channel_change":
        # Less relevant if already on a clean channel (low utilization)
        util = float(row.get("channel_utilization_pct", 50))
        if util < 30:
            relevance *= 0.6
        elif util > 80:
            relevance *= 1.15

    elif action_category == "reduce_clients":
        # More relevant when client count is actually high
        clients = float(row.get("clients", 10))
        if clients > 40:
            relevance *= 1.2
        elif clients < 10:
            relevance *= 0.5

    elif action_category == "roam_stronger_ap":
        # More relevant when RSSI is actually weak
        rssi = float(row.get("rssi_dbm", -65))
        if rssi < -80:
            relevance *= 1.2
        elif rssi > -55:
            relevance *= 0.5

    elif action_category == "improve_position":
        rssi = float(row.get("rssi_dbm", -65))
        snr = float(row.get("snr_db", 20))
        if rssi < -75 or snr < 10:
            relevance *= 1.15
        elif rssi > -55 and snr > 25:
            relevance *= 0.6

    elif action_category == "reduce_bandwidth":
        # More relevant when on wide channels with high utilization
        bw = int(row.get("bandwidth_mhz", 80))
        util = float(row.get("channel_utilization_pct", 50))
        if bw >= 80 and util > 70:
            relevance *= 1.1

    return round(min(max(relevance, 0.0), 100.0), 2)


# ============================================================
# BASIC SIMULATION
# ============================================================

def simulate_action(
    row: pd.Series,
    action_category: str,
    primary_cause: str = "Channel Congestion",
) -> SimulationResult:
    """
    Simulate a candidate remediation.

    IMPORTANT:
    This is a controlled software model.
    It is not a physical RF simulator.
    """

    current_throughput = float(row["throughput_mbps"])
    current_latency = float(row["latency_ms"])
    current_quality = float(row["quality_score"])

    predicted_throughput = current_throughput
    predicted_latency = current_latency
    predicted_quality = current_quality

    # Telemetry-mechanism deltas (default: no underlying change).
    rssi_delta_db = 0.0
    snr_delta_db = 0.0
    utilization_delta_pct = 0.0
    clients_delta = 0
    retry_delta_pct = 0.0
    packet_loss_delta_pct = 0.0

    band = str(row.get("band", "5"))
    current_channel = int(row.get("channel", 36))

    # Dynamic relevance based on cause and telemetry
    relevance = _calculate_relevance(action_category, primary_cause, row)

    # --------------------------------------------------------
    # 1. CHANNEL CHANGE
    # --------------------------------------------------------

    if action_category == "channel_change":

        # Simulate modest improvement from reduced contention
        predicted_throughput *= 1.15
        predicted_latency *= 0.90
        predicted_quality += 6

        # Mechanism: moving to a cleaner channel reduces co-channel
        # contention (utilization/retries), NOT physical signal strength.
        rssi_delta_db = 0.0
        snr_delta_db = 0.0
        utilization_delta_pct = -15.0
        retry_delta_pct = -2.0

        target_channel = _channel_for_band(band, current_channel)

        action = (
            f"Change channel "
            f"{current_channel} → {target_channel}"
        )

        rationale = (
            f"Moving from channel {current_channel} to {target_channel} "
            "may reduce co-channel interference and contention."
        )

    # --------------------------------------------------------
    # 2. REDUCE CLIENT CONTENTION
    # --------------------------------------------------------

    elif action_category == "reduce_clients":

        current_clients = int(row["clients"])
        new_clients = max(
            1,
            current_clients - 10,
        )

        reduction = current_clients - new_clients

        predicted_throughput *= (
            1 + min(reduction * 0.012, 0.35)
        )

        predicted_latency *= max(
            0.75,
            1 - reduction * 0.012,
        )

        predicted_quality += min(
            reduction * 0.3,
            15,
        )

        # Mechanism: fewer associated clients reduce airtime contention.
        clients_delta = -reduction
        utilization_delta_pct = -reduction * 1.05
        retry_delta_pct = -reduction * 0.15

        action = (
            f"Reduce active clients "
            f"{current_clients} → {new_clients}"
        )

        rationale = (
            "Reduces competition for shared wireless airtime "
            "by offloading or limiting associated clients."
        )

    # --------------------------------------------------------
    # 3. REDUCE BANDWIDTH
    # --------------------------------------------------------

    elif action_category == "reduce_bandwidth":

        current_bandwidth = int(
            row["bandwidth_mhz"]
        )

        target_bandwidth = (
            80
            if current_bandwidth > 80
            else 40
        )

        predicted_throughput *= 0.88
        predicted_latency *= 1.05

        # Mechanism: narrower channel reduces overlap/occupancy but
        # caps achievable rate (already reflected in throughput).
        utilization_delta_pct = -8.0

        action = (
            f"Reduce bandwidth "
            f"{current_bandwidth} → "
            f"{target_bandwidth} MHz"
        )

        rationale = (
            "Narrower channel reduces overlap and occupancy, "
            "trading peak capacity for stability."
        )

    # --------------------------------------------------------
    # 4. ROAM TO STRONGER AP
    # --------------------------------------------------------

    elif action_category == "roam_stronger_ap":

        # Simulate stronger signal conditions.
        predicted_throughput *= 1.30
        predicted_latency *= 0.85
        predicted_quality += 18

        # Mechanism: association with a closer/stronger AP directly
        # improves received signal (RSSI/SNR), which raises MCS,
        # lowers retries and loss. Utilization is unchanged — the
        # client simply moves to a different (possibly less loaded)
        # AP, modeled conservatively as a small relief.
        rssi_delta_db = +15.0
        snr_delta_db = +15.0
        retry_delta_pct = -3.0
        packet_loss_delta_pct = -0.5
        utilization_delta_pct = -5.0

        action = (
            "Roam client to stronger AP"
        )

        rationale = (
            "Directly targets poor received signal quality "
            "by moving the client to a stronger coverage area."
        )

    # --------------------------------------------------------
    # 5. IMPROVE CLIENT POSITION
    # --------------------------------------------------------

    elif action_category == "improve_position":

        predicted_throughput *= 1.25
        predicted_latency *= 0.88
        predicted_quality += 14

        # Mechanism: physically moving the client improves RF
        # conditions, similar to roaming but slightly weaker.
        rssi_delta_db = +10.0
        snr_delta_db = +10.0
        retry_delta_pct = -2.0
        packet_loss_delta_pct = -0.4

        action = (
            "Move client to improved AP position"
        )

        rationale = (
            "Tests whether improved client-to-AP signal "
            "conditions resolve the RF-quality impairment."
        )

    else:

        action = "No action"

        rationale = (
            "No remediation action selected."
        )

        relevance = 0.0

    predicted_quality = min(
        100,
        max(0, predicted_quality),
    )

    improvement = (
        (
            predicted_throughput
            - current_throughput
        )
        / max(current_throughput, 1)
    ) * 100

    return SimulationResult(
        action=action,
        predicted_throughput=round(
            predicted_throughput,
            2,
        ),
        predicted_latency=round(
            predicted_latency,
            2,
        ),
        predicted_quality=round(
            predicted_quality,
            2,
        ),
        improvement=round(
            improvement,
            2,
        ),
        relevance_score=relevance,
        rationale=rationale,
        action_category=action_category,
        rssi_delta_db=rssi_delta_db,
        snr_delta_db=snr_delta_db,
        utilization_delta_pct=utilization_delta_pct,
        clients_delta=clients_delta,
        retry_delta_pct=retry_delta_pct,
        packet_loss_delta_pct=packet_loss_delta_pct,
    )


# ============================================================
# CAUSE-SPECIFIC ACTION LIBRARY
# ============================================================

CAUSE_ACTIONS = {
    "weak signal / rf quality": [
        "roam_stronger_ap",
        "improve_position",
        "channel_change",
        "reduce_bandwidth",
    ],

    "transmission reliability": [
        "roam_stronger_ap",
        "channel_change",
        "reduce_clients",
    ],

    "channel congestion": [
        "channel_change",
        "reduce_clients",
        "reduce_bandwidth",
    ],

    "latency / queueing": [
        "reduce_clients",
        "channel_change",
        "reduce_bandwidth",
    ],
}


# ============================================================
# ROOT-CAUSE ACTION MATCHING
# ============================================================

def get_actions_for_cause(
    primary_cause: str,
) -> list[str]:

    normalized = (
        primary_cause
        .strip()
        .lower()
    )

    return CAUSE_ACTIONS.get(
        normalized,
        [
            "channel_change",
            "reduce_clients",
        ],
    )


# ============================================================
# ACTION RANKING
# ============================================================

def rank_actions(
    row: pd.Series,
    root_causes: list[dict],
) -> list[SimulationResult]:

    if not root_causes:
        return []

    primary_cause = root_causes[0]["name"]

    action_categories = get_actions_for_cause(
        primary_cause
    )

    results: list[SimulationResult] = []

    for category in action_categories:

        result = simulate_action(
            row,
            category,
            primary_cause,
        )

        # ----------------------------------------------------
        # FINAL ACTION SCORE
        # ----------------------------------------------------
        #
        # Root-cause relevance is more important than
        # raw simulation improvement.
        #
        final_score = (
            result.relevance_score * 0.70
            + max(
                result.improvement,
                -100,
            ) * 0.30
        )

        # Store temporary ranking attribute.
        result._ranking_score = final_score

        results.append(result)

    results.sort(
        key=lambda result:
        getattr(
            result,
            "_ranking_score",
            0,
        ),
        reverse=True,
    )

    return results


# ============================================================
# PUBLIC API
# ============================================================

def find_best_action(
    row: pd.Series,
    root_causes: list[dict] | None = None,
) -> list[SimulationResult]:

    if root_causes is None:
        root_causes = [
            {
                "name": "Channel Congestion",
                "score": 50.0,
                "evidence": [],
            }
        ]

    return rank_actions(
        row,
        root_causes,
    )