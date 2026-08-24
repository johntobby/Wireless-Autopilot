import pandas as pd

from app.analysis.recovery import simulate_recovery
from app.autopilot import run_autopilot


def main() -> None:
    telemetry = pd.read_csv(
        "data/wifi_telemetry.csv"
    )

    row = telemetry.sort_values(
        "quality_score",
        ascending=True,
    ).iloc[0]

    result = run_autopilot(row)

    recommended = result[
        "recommended_action"
    ]

    if recommended is None:
        print(
            "No recommended action available."
        )
        return

    recovery = simulate_recovery(
        row,
        recommended,
    )

    print("=" * 70)
    print("                 RECOVERY VALIDATION")
    print("=" * 70)

    print()
    print(
        f"Action: {recovery.action}"
    )

    print("\nBEFORE FIX")
    print("-" * 70)

    print(
        f"Health     : "
        f"{recovery.before_health:.2f}/100"
    )

    print(
        f"Throughput : "
        f"{recovery.before_throughput:.2f} Mbps"
    )

    print(
        f"Latency    : "
        f"{recovery.before_latency:.2f} ms"
    )

    print(
        f"Quality    : "
        f"{recovery.before_quality:.2f}"
    )

    print("\nAFTER SIMULATED FIX")
    print("-" * 70)

    print(
        f"Health     : "
        f"{recovery.after_health:.2f}/100"
    )

    print(
        f"Throughput : "
        f"{recovery.after_throughput:.2f} Mbps"
    )

    print(
        f"Latency    : "
        f"{recovery.after_latency:.2f} ms"
    )

    print(
        f"Quality    : "
        f"{recovery.after_quality:.2f}"
    )

    print("\nRECOVERY ANALYSIS")
    print("-" * 70)

    print(
        f"Throughput improvement : "
        f"{recovery.throughput_recovery_pct:.2f}%"
    )

    print(
        f"Latency improvement    : "
        f"{recovery.latency_improvement_pct:.2f}%"
    )

    print(
        f"Quality improvement    : "
        f"{recovery.quality_improvement:.2f}"
    )

    print(
        f"Health improvement     : "
        f"{recovery.health_improvement:.2f}"
    )

    print(
        f"Recovery status        : "
        f"{recovery.recovery_status}"
    )

    print()
    print(
        recovery.explanation
    )

    print()
    print("=" * 70)


if __name__ == "__main__":
    main()