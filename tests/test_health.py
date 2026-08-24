import pandas as pd

from app.analysis.health import calculate_health


def main() -> None:
    df = pd.read_csv("data/wifi_telemetry.csv")

    row = df.iloc[0]

    result = calculate_health(row)

    print("=== WIRELESS HEALTH ENGINE ===")
    print(f"Signal Score      : {result.signal_score}")
    print(f"Congestion Score  : {result.congestion_score}")
    print(f"Reliability Score : {result.reliability_score}")
    print(f"Latency Score     : {result.latency_score}")
    print(f"Overall Score     : {result.overall_score}")
    print(f"Status            : {result.status}")


if __name__ == "__main__":
    main()