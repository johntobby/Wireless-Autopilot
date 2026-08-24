import pandas as pd

from app.analysis.breakpoint import find_breakpoint


def main() -> None:
    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    row = telemetry.iloc[0]

    result = find_breakpoint(
        row,
        minimum_clients=int(row["clients"]),
        maximum_clients=int(row["clients"]) + 100,
    )

    print("=" * 70)
    print("                 AUTO BREAK")
    print("=" * 70)

    print()
    print(
        f"Current clients : "
        f"{int(row['clients'])}"
    )

    print(
        f"Failure threshold: "
        f"{result.threshold_clients} clients"
    )

    print(
        f"Health score     : "
        f"{result.health_score}/100"
    )

    print(
        f"Status           : "
        f"{result.status}"
    )

    print(
        f"Throughput       : "
        f"{result.throughput_mbps} Mbps"
    )

    print(
        f"Latency          : "
        f"{result.latency_ms} ms"
    )

    print(
        f"Utilization      : "
        f"{result.utilization_pct}%"
    )

    print(
        f"Retry rate       : "
        f"{result.retry_rate_pct}%"
    )

    print(
        f"Search iterations: "
        f"{result.iterations}"
    )

    print()
    print(
        f"Explanation: "
        f"{result.explanation}"
    )

    print()
    print("=" * 70)


if __name__ == "__main__":
    main()