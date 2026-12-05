import pandas as pd

from app.analysis.root_cause import analyze_root_cause


def main() -> None:
    df = pd.read_csv("data/wifi_telemetry.csv")

    # Select a suspicious row.
    row = df.sort_values(
        "channel_utilization_pct",
        ascending=False,
    ).iloc[0]

    causes = analyze_root_cause(row)

    print("=== ROOT CAUSE ANALYSIS ===")

    print(
        f"Channel utilization: "
        f"{row['channel_utilization_pct']:.1f}%"
    )

    print(
        f"Clients: {int(row['clients'])}"
    )

    print()

    for index, cause in enumerate(causes, start=1):
        print(
            f"{index}. {cause.name} "
            f"(confidence score: {cause.score})"
        )

        for evidence in cause.evidence:
            print(f"   - {evidence}")

        print()


if __name__ == "__main__":
    main()