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


# ============================================================
# BASIC SIMULATION
# ============================================================

def simulate_action(
    row: pd.Series,
    action_category: str,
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

    # --------------------------------------------------------
    # 1. CHANNEL CHANGE
    # --------------------------------------------------------

    if action_category == "channel_change":

        predicted_throughput *= 1.20
        predicted_latency *= 0.88
        predicted_quality += 8

        action = (
            f"Change channel "
            f"{int(row['channel'])} → 149"
        )

        rationale = (
            "Tests whether moving to another channel "
            "reduces contention or interference."
        )

        relevance = 55.0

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
            1 + min(reduction * 0.01, 0.35)
        )

        predicted_latency *= max(
            0.75,
            1 - reduction * 0.01,
        )

        predicted_quality += min(
            reduction * 0.25,
            15,
        )

        action = (
            f"Reduce active clients "
            f"{current_clients} → {new_clients}"
        )

        rationale = (
            "Reduces competition for shared wireless airtime."
        )

        relevance = 30.0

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

        predicted_throughput *= 0.92
        predicted_latency *= 1.03

        action = (
            f"Reduce bandwidth "
            f"{current_bandwidth} → "
            f"{target_bandwidth} MHz"
        )

        rationale = (
            "Trades peak capacity for potentially reduced "
            "channel occupancy."
        )

        relevance = 40.0

    # --------------------------------------------------------
    # 4. ROAM TO STRONGER AP
    # --------------------------------------------------------

    elif action_category == "roam_stronger_ap":

        # Simulate stronger signal conditions.
        predicted_throughput *= 1.28
        predicted_latency *= 0.90
        predicted_quality += 16

        action = (
            "Roam client to stronger AP"
        )

        rationale = (
            "Directly targets poor received signal quality "
            "by moving the client to a stronger coverage area."
        )

        relevance = 92.0

    # --------------------------------------------------------
    # 5. IMPROVE CLIENT POSITION
    # --------------------------------------------------------

    elif action_category == "improve_position":

        predicted_throughput *= 1.22
        predicted_latency *= 0.92
        predicted_quality += 12

        action = (
            "Move client to improved AP position"
        )

        rationale = (
            "Tests whether improved client-to-AP signal "
            "conditions resolve the RF-quality impairment."
        )

        relevance = 88.0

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