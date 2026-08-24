import pandas as pd

from app.ai.agent import WirelessAgent


def main() -> None:

    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    row = telemetry.sort_values(
        "quality_score",
        ascending=True,
    ).iloc[0]

    agent = WirelessAgent(
        row
    )

    result = agent.full_analysis()

    summary = result[
        "engineering_summary"
    ]

    print("=" * 75)
    print("              FULL AI ENGINEERING MISSION")
    print("=" * 75)

    print("\nNETWORK")
    print("-" * 75)

    print(
        f"Status              : "
        f"{summary['network_status']}"
    )

    print(
        f"Health Score        : "
        f"{summary['health_score']:.2f}/100"
    )

    print(
        f"Diagnostic Confidence: "
        f"{summary['diagnostic_confidence']:.2f}/100"
    )

    print("\nPRIMARY ROOT CAUSE")
    print("-" * 75)

    print(
        f"{summary['primary_root_cause']} "
        f"({summary['primary_cause_score']:.2f}/100)"
    )

    print("\nRECOMMENDED ACTION")
    print("-" * 75)

    print(
        summary["recommended_action"]
    )

    print(
        f"Simulated improvement: "
        f"{summary['simulated_improvement']:.2f}%"
    )

    print("\nFAILURE THRESHOLD")
    print("-" * 75)

    print(
        f"Threshold clients: "
        f"{summary['failure_threshold_clients']}"
    )

    print("\nRECOVERY")
    print("-" * 75)

    print(
        f"Status: "
        f"{summary['recovery_status']}"
    )

    print("\n")
    print("=" * 75)


if __name__ == "__main__":
    main()