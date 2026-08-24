from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest


FEATURES = [
    "rssi_dbm",
    "snr_db",
    "channel_utilization_pct",
    "retry_rate_pct",
    "packet_loss_pct",
    "mcs",
    "throughput_mbps",
    "latency_ms",
    "clients",
]


MODEL_PATH = Path("models/isolation_forest.joblib")


def train_anomaly_model(df: pd.DataFrame) -> IsolationForest:
    """
    Train an Isolation Forest using wireless telemetry.
    """

    X = df[FEATURES]

    model = IsolationForest(
        n_estimators=200,
        contamination=0.05,
        random_state=42,
    )

    model.fit(X)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    return model


def load_anomaly_model() -> IsolationForest:
    """
    Load an already trained anomaly model.
    """

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Anomaly model does not exist. Train it first."
        )

    return joblib.load(MODEL_PATH)


def detect_anomalies(
    df: pd.DataFrame,
    model: IsolationForest,
) -> pd.DataFrame:
    """
    Add anomaly labels and anomaly scores to the dataset.
    """

    result = df.copy()

    X = result[FEATURES]

    predictions = model.predict(X)
    scores = model.decision_function(X)

    result["anomaly_label"] = predictions
    result["anomaly_score"] = scores

    result["is_anomaly"] = result["anomaly_label"] == -1

    return result