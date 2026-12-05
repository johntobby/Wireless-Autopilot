import pandas as pd

from app.analysis.predictive import analyze_trajectory
from app.data.timeline import build_timeline


def main() -> None:

    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    timeline = build_timeline(
        telemetry
    )

    result = analyze_trajectory(
        timeline
    )

    print("=" * 70)
    print("             PREDICTIVE WIRELESS ANALYSIS")
    print("=" * 70)

    print("\nTRAJECTORY")
    print("-" * 70)

    for metric, values in result["trends"].items():

        print(
            f"{metric}: "
            f"{values['start']} -> "
            f"{values['end']} "
            f"({values['direction']})"
        )

    prediction = result["failure_prediction"]

    print("\nFAILURE RISK")
    print("-" * 70)

    print(
        f"Risk Score : "
        f"{prediction['risk_score']}/100"
    )

    print(
        f"Status     : "
        f"{prediction['status']}"
    )

    print(
        f"Horizon    : "
        f"{prediction['horizon_steps']} steps"
    )

    print("\nREASONS")
    print("-" * 70)

    for reason in prediction["reasons"]:
        print(f"- {reason}")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()