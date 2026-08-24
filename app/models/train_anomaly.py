import pandas as pd

from app.models.anomaly import train_anomaly_model


def main() -> None:
    df = pd.read_csv("data/wifi_telemetry.csv")

    model = train_anomaly_model(df)

    print("Anomaly model trained successfully.")
    print(f"Training records: {len(df)}")
    print(f"Features used: {len(model.feature_names_in_)}")


if __name__ == "__main__":
    main()