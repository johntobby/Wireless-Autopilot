import pandas as pd

from app.models.anomaly import (
    detect_anomalies,
    load_anomaly_model,
)


def main() -> None:
    df = pd.read_csv("data/wifi_telemetry.csv")

    model = load_anomaly_model()

    result = detect_anomalies(df, model)

    total_anomalies = result["is_anomaly"].sum()

    print("=== ANOMALY DETECTOR ===")
    print(f"Total records : {len(result)}")
    print(f"Anomalies     : {total_anomalies}")

    print()
    print("Top suspicious records:")

    suspicious = result.sort_values("anomaly_score").head(10)

    print(
        suspicious[
            [
                "band",
                "channel",
                "clients",
                "rssi_dbm",
                "snr_db",
                "channel_utilization_pct",
                "retry_rate_pct",
                "packet_loss_pct",
                "throughput_mbps",
                "latency_ms",
                "anomaly_score",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()