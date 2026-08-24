from __future__ import annotations

from typing import Any

import pandas as pd

from app.ai.tools import (
    diagnose_network,
    find_network_breakpoint,
    inspect_network,
    simulate_recommended_fix,
)


class WirelessAgent:
    """
    Controlled AI wireless engineering agent.

    The agent does not execute arbitrary code.
    It only invokes predefined wireless-analysis tools.
    """

    def __init__(
        self,
        row: pd.Series,
    ) -> None:
        self.row = row

    # ========================================================
    # TOOL 1 — INSPECT
    # ========================================================

    def inspect(
        self,
    ) -> dict[str, Any]:

        return inspect_network(
            self.row
        )

    # ========================================================
    # TOOL 2 — DIAGNOSE
    # ========================================================

    def diagnose(
        self,
    ) -> dict[str, Any]:

        return diagnose_network(
            self.row
        )

    # ========================================================
    # TOOL 3 — FIND BREAKPOINT
    # ========================================================

    def find_breakpoint(
        self,
    ) -> dict[str, Any]:

        return find_network_breakpoint(
            self.row
        )

    # ========================================================
    # TOOL 4 — SIMULATE FIX
    # ========================================================

    def simulate_fix(
        self,
    ) -> dict[str, Any]:

        return simulate_recommended_fix(
            self.row
        )

    # ========================================================
    # FULL ENGINEERING MISSION
    # ========================================================

    def full_analysis(
        self,
    ) -> dict[str, Any]:
        """
        Execute the complete wireless-engineering workflow.
        """

        inspection = self.inspect()

        diagnosis = self.diagnose()

        breakpoint = self.find_breakpoint()

        recovery = self.simulate_fix()

        # ----------------------------------------------------
        # ENGINEERING SUMMARY
        # ----------------------------------------------------

        root_causes = diagnosis.get(
            "root_causes",
            [],
        )

        recommended = diagnosis.get(
            "recommended_action"
        )

        if root_causes:

            primary_cause = (
                root_causes[0]["name"]
            )

            primary_score = (
                root_causes[0]["score"]
            )

        else:

            primary_cause = "Unknown"
            primary_score = 0.0

        if recommended:

            recommended_action = (
                recommended["action"]
            )

            simulated_improvement = (
                recommended["improvement"]
            )

        else:

            recommended_action = (
                "No action available"
            )

            simulated_improvement = 0.0

        return {
            "inspection": inspection,

            "diagnosis": diagnosis,

            "breakpoint": breakpoint,

            "recovery": recovery,

            "engineering_summary": {
                "network_status": (
                    diagnosis["health"]["status"]
                ),

                "health_score": (
                    diagnosis["health"]["overall_score"]
                ),

                "primary_root_cause": (
                    primary_cause
                ),

                "primary_cause_score": (
                    primary_score
                ),

                "recommended_action": (
                    recommended_action
                ),

                "simulated_improvement": (
                    simulated_improvement
                ),

                "recovery_status": (
                    recovery.get(
                        "status",
                        "UNKNOWN",
                    )
                ),

                "failure_threshold_clients": (
                    breakpoint.get(
                        "threshold_clients"
                    )
                ),

                "diagnostic_confidence": (
                    diagnosis.get(
                        "confidence"
                    )
                ),
            },
        }