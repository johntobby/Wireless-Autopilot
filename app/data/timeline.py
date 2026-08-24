from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class TimelineConfig:
    steps: int = 30
    seed_row: int = 0


def build_timeline(
    telemetry: pd.DataFrame,
    config: TimelineConfig | None = None,
) -> pd.DataFrame:
    """
    Create a simulated time-series network timeline.

    The timeline deliberately introduces gradual degradation
    so the prediction layer has a trend to detect.

    This is a software simulation, not a real wireless trace.
    """

    if config is None:
        config = TimelineConfig()

    base = telemetry.iloc[
        config.seed_row
    ].copy()

    rows: list[dict] = []

    for step in range(config.steps):

        progress = step / max(
            config.steps - 1,
            1,
        )

        # -----------------------------------------------------
        # Gradual network degradation
        # -----------------------------------------------------

        clients = int(
            base["clients"]
            + progress * 35
        )

        utilization = min(
            98.0,
            base["channel_utilization_pct"]
            + progress * 38,
        )

        retry_rate = min(
            30.0,
            base["retry_rate_pct"]
            + progress * 12,
        )

        packet_loss = min(
            12.0,
            base["packet_loss_pct"]
            + progress * 2.5,
        )

        throughput = max(
            5.0,
            base["throughput_mbps"]
            * (1 - progress * 0.65),
        )

        latency = (
            base["latency_ms"]
            + progress * 28
        )

        # RF metrics degrade gradually as the scenario worsens.
        rssi = max(
            -90.0,
            base["rssi_dbm"]
            - progress * 8,
        )

        snr = max(
            2.0,
            base["snr_db"]
            - progress * 8,
        )

        mcs = max(
            0.0,
            base["mcs"]
            - progress * 2.5,
        )

        rows.append(
            {
                "timestamp": (
                    f"T+{step:02d}"
                ),
                "step": step,
                "clients": clients,
                "rssi_dbm": round(
                    rssi,
                    2,
                ),
                "snr_db": round(
                    snr,
                    2,
                ),
                "channel_utilization_pct": round(
                    utilization,
                    2,
                ),
                "retry_rate_pct": round(
                    retry_rate,
                    2,
                ),
                "packet_loss_pct": round(
                    packet_loss,
                    2,
                ),
                "throughput_mbps": round(
                    throughput,
                    2,
                ),
                "latency_ms": round(
                    latency,
                    2,
                ),
                "mcs": round(
                    mcs,
                    2,
                ),
            }
        )

    return pd.DataFrame(rows)


if __name__ == "__main__":

    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    timeline = build_timeline(
        telemetry
    )

    timeline.to_csv(
        "data/wireless_timeline.csv",
        index=False,
    )

    print(
        f"Generated {len(timeline)} "
        f"time-series observations."
    )

    print(
        "Saved to "
        "data/wireless_timeline.csv"
    )