from __future__ import annotations

from typing import Any

import pandas as pd

from app.ai.agent import WirelessAgent
from app.data.chaos import apply_chaos_scenario


def run_demo(
    telemetry: pd.DataFrame,
    scenario_index: int = 0,
    failure: str = "AP OVERLOAD",
) -> dict[str, Any]:
    """
    Execute the complete Wireless Autopilot demo workflow.

    This intentionally uses simulated telemetry.
    """

    normal_row = telemetry.iloc[
        scenario_index
    ].copy()

    failed_row = apply_chaos_scenario(
        normal_row,
        failure,
    )

    agent = WirelessAgent(
        failed_row
    )

    result = agent.full_analysis()

    return {
        "scenario": failure,
        "normal_state": normal_row.to_dict(),
        "failed_state": failed_row.to_dict(),
        "analysis": result,
    }