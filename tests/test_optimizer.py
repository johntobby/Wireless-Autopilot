import pandas as pd

from app.analysis.optimizer import find_best_action
from app.analysis.root_cause import analyze_root_cause


def main() -> None:

    df = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    row = df.sort_values(
        "quality_score",
        ascending=True,
    ).iloc[0]

    causes = analyze_root_cause(row)

    root_causes = [
        {
            "name": cause.name,
            "score": cause.score,
            "evidence": cause.evidence,
        }
        for cause in causes
    ]

    results = find_best_action(
        row,
        root_causes=root_causes,
    )

    print("=" * 70)
    print("             CAUSE-AWARE OPTIMIZER")
    print("=" * 70)

    print("\nPRIMARY ROOT CAUSE")
    print("-" * 70)

    print(
        f"{root_causes[0]['name']} "
        f"({root_causes[0]['score']:.2f})"
    )

    print("\nCURRENT STATE")
    print("-" * 70)

    print(
        f"Throughput : "
        f"{row['throughput_mbps']:.2f} Mbps"
    )

    print(
        f"Latency    : "
        f"{row['latency_ms']:.2f} ms"
    )

    print(
        f"Quality    : "
        f"{row['quality_score']:.2f}"
    )

    print("\nCAUSE-SPECIFIC ACTIONS")
    print("-" * 70)

    for index, result in enumerate(
        results,
        start=1,
    ):

        action_str = result.action.replace('→', '->')
        print(
            f"{index}. {action_str}"
        )

        print(
            f"   Category       : "
            f"{result.action_category}"
        )

        print(
            f"   Relevance      : "
            f"{result.relevance_score:.2f}"
        )

        print(
            f"   Improvement    : "
            f"{result.improvement:.2f}%"
        )

        print(
            f"   Throughput     : "
            f"{result.predicted_throughput:.2f} Mbps"
        )

        print(
            f"   Latency        : "
            f"{result.predicted_latency:.2f} ms"
        )

        print(
            f"   Quality        : "
            f"{result.predicted_quality:.2f}"
        )

        print(
            f"   Why it matters : "
            f"{result.rationale}"
        )

        print()

    if results:

        best = results[0]

        print("BEST REMEDIATION")
        print("-" * 70)

        print(
            f"Action          : "
            f"{best.action}"
        )

        print(
            f"Relevance       : "
            f"{best.relevance_score:.2f}"
        )

        print(
            f"Improvement     : "
            f"{best.improvement:.2f}%"
        )

        print(
            f"Reason          : "
            f"{best.rationale}"
        )

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()