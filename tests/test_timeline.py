import pandas as pd

from app.data.timeline import build_timeline


def main() -> None:

    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    timeline = build_timeline(
        telemetry
    )

    print("=" * 70)
    print("                 WIRELESS TIME MACHINE")
    print("=" * 70)

    print()

    print(
        timeline[
            [
                "timestamp",
                "clients",
                "channel_utilization_pct",
                "retry_rate_pct",
                "throughput_mbps",
                "latency_ms",
            ]
        ].to_string(
            index=False
        )
    )

    print()
    print("=" * 70)


if __name__ == "__main__":
    main()