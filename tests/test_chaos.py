import pandas as pd

from app.data.chaos import apply_chaos_scenario


def main() -> None:
    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    row = telemetry.iloc[0]

    scenarios = [
        "NORMAL",
        "CHANNEL CONGESTION",
        "WEAK SIGNAL",
        "INTERFERENCE",
        "AP OVERLOAD",
        "ROAMING EVENT",
        "MIXED FAILURE",
    ]

    print("=" * 70)
    print("                 WIRELESS CHAOS LAB")
    print("=" * 70)

    print("\nBASELINE")
    print("-" * 70)
    print(
        f"Throughput : {row['throughput_mbps']:.2f} Mbps"
    )
    print(
        f"Latency    : {row['latency_ms']:.2f} ms"
    )
    print(
        f"Clients    : {int(row['clients'])}"
    )
    print(
        f"Utilization: "
        f"{row['channel_utilization_pct']:.2f}%"
    )
    print(
        f"RSSI       : {row['rssi_dbm']:.2f} dBm"
    )

    for scenario in scenarios:

        result = apply_chaos_scenario(
            row,
            scenario,
        )

        print()
        print("=" * 70)
        print(scenario)
        print("=" * 70)

        print(
            f"Throughput : "
            f"{result['throughput_mbps']:.2f} Mbps"
        )

        print(
            f"Latency    : "
            f"{result['latency_ms']:.2f} ms"
        )

        print(
            f"Clients    : "
            f"{int(result['clients'])}"
        )

        print(
            f"Utilization: "
            f"{result['channel_utilization_pct']:.2f}%"
        )

        print(
            f"Retry Rate : "
            f"{result['retry_rate_pct']:.2f}%"
        )

        print(
            f"RSSI       : "
            f"{result['rssi_dbm']:.2f} dBm"
        )

        print(
            f"SNR        : "
            f"{result['snr_db']:.2f} dB"
        )


if __name__ == "__main__":
    main()