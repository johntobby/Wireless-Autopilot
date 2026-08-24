import pandas as pd

from app.analysis.trend import (
    calculate_failure_prediction,
    calculate_trend,
)
from app.data.timeline import build_timeline


def main() -> None:

    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    timeline = build_timeline(
        telemetry
    )

    print("=" * 70)
    print("             WIRELESS TREND ENGINE")
    print("=" * 70)

    metrics = [
        "channel_utilization_pct",
        "retry_rate_pct",
        "throughput_mbps",
        "latency_ms",
    ]

    for metric in metrics:

        trend = calculate_trend(
            timeline,
            metric,
        )

        print()
        print(metric)
        print("-" * 70)

        print(
            f"Start value   : "
            f"{trend.start_value}"
        )

        print(
            f"End value     : "
            f"{trend.end_value}"
        )

        print(
            f"Change        : "
            f"{trend.change}"
        )

        print(
            f"Rate/step     : "
            f"{trend.rate_per_step}"
        )

        print(
            f"Direction     : "
            f"{trend.direction}"
        )

    prediction = calculate_failure_prediction(
        timeline
    )

    print()
    print("=" * 70)
    print("             FAILURE PREDICTION")
    print("=" * 70)

    print(
        f"Risk Score    : "
        f"{prediction.risk_score}/100"
    )

    print(
        f"Status        : "
        f"{prediction.status}"
    )

    print(
        f"Horizon       : "
        f"{prediction.horizon_steps}"
    )

    print()
    print("Reasons:")

    for reason in prediction.reasons:
        print(f"- {reason}")

    print()
    print("=" * 70)


if __name__ == "__main__":
    main()