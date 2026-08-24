from __future__ import annotations

import random
from typing import Dict, List

import numpy as np


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Keep a value inside a specified range."""
    return max(minimum, min(value, maximum))


def generate_scenario(
    n_samples: int = 1000,
    seed: int = 42,
) -> List[Dict[str, float]]:
    """
    Generate synthetic but correlated Wi-Fi telemetry.

    The goal is not to perfectly model RF behavior.
    The goal is to create realistic engineering-style
    telemetry for developing and testing our software.
    """

    random.seed(seed)
    np.random.seed(seed)

    rows: List[Dict[str, float]] = []

    for _ in range(n_samples):
        band = random.choice(["2.4", "5", "6"])

        if band == "2.4":
            channel = random.choice([1, 6, 11])
            bandwidth = random.choice([20, 40])
        elif band == "5":
            channel = random.choice([36, 40, 44, 48, 149, 153, 157, 161])
            bandwidth = random.choice([20, 40, 80])
        else:
            channel = random.choice([5, 21, 37, 53, 69, 85])
            bandwidth = random.choice([80, 160, 320])

        clients = random.randint(1, 60)

        rssi = random.uniform(-85, -45)
        noise_floor = random.uniform(-100, -85)
        snr = rssi - noise_floor

        # Base channel utilization rises with client count.
        utilization = 15 + clients * 1.1 + random.gauss(0, 8)
        utilization = clamp(utilization, 5, 99)

        # Retry rate rises as signal quality worsens and
        # channel utilization increases.
        retry_rate = (
            1.5
            + max(0, 25 - snr) * 0.45
            + max(0, utilization - 60) * 0.20
            + random.gauss(0, 1.5)
        )
        retry_rate = clamp(retry_rate, 0, 40)

        # Packet loss follows a similar relationship.
        packet_loss = (
            max(0, retry_rate - 8) * 0.18
            + max(0, 15 - snr) * 0.08
            + random.gauss(0, 0.4)
        )
        packet_loss = clamp(packet_loss, 0, 15)

        # Approximate MCS as signal quality and congestion effects.
        mcs = (
            4
            + snr / 5
            - max(0, utilization - 60) / 20
            - retry_rate / 12
            + random.gauss(0, 1)
        )
        mcs = clamp(mcs, 0, 11)

        # Estimate achievable throughput.
        width_factor = {
            20: 0.55,
            40: 0.75,
            80: 1.0,
            160: 1.7,
            320: 2.6,
        }[bandwidth]

        band_factor = {
            "2.4": 0.65,
            "5": 1.0,
            "6": 1.15,
        }[band]

        theoretical_rate = (
            (mcs + 1)
            * 18
            * width_factor
            * band_factor
        )

        throughput = (
            theoretical_rate
            * (1 - utilization / 125)
            * (1 - packet_loss / 100)
            * random.uniform(0.82, 1.02)
        )
        throughput = max(1, throughput)

        latency = (
            4
            + utilization * 0.22
            + retry_rate * 0.65
            + packet_loss * 1.5
            + random.gauss(0, 2)
        )
        latency = max(1, latency)

        quality_score = (
            100
            - max(0, utilization - 50) * 0.35
            - retry_rate * 0.9
            - packet_loss * 2.5
            - max(0, 20 - snr) * 0.8
        )
        quality_score = clamp(quality_score, 0, 100)

        rows.append(
            {
                "band": band,
                "channel": channel,
                "bandwidth_mhz": bandwidth,
                "clients": clients,
                "rssi_dbm": round(rssi, 2),
                "noise_floor_dbm": round(noise_floor, 2),
                "snr_db": round(snr, 2),
                "channel_utilization_pct": round(utilization, 2),
                "retry_rate_pct": round(retry_rate, 2),
                "packet_loss_pct": round(packet_loss, 2),
                "mcs": round(mcs, 2),
                "throughput_mbps": round(throughput, 2),
                "latency_ms": round(latency, 2),
                "quality_score": round(quality_score, 2),
            }
        )

    return rows


if __name__ == "__main__":
    import pandas as pd

    data = generate_scenario(1000)

    df = pd.DataFrame(data)

    output_path = "data/wifi_telemetry.csv"
    df.to_csv(output_path, index=False)

    print(f"Generated {len(df)} records.")
    print(f"Saved to: {output_path}")
    print()
    print(df.head())