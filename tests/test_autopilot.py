import pandas as pd

from app.autopilot import run_autopilot
from app.analysis.ai_engineer import build_engineer_prompt


def main() -> None:
    df = pd.read_csv("data/wifi_telemetry.csv")

    # Select a degraded-looking record.
    row = df.sort_values(
        "quality_score",
        ascending=True,
    ).iloc[0]

    result = run_autopilot(row)

    print("=" * 60)
    print("             WIRELESS AUTOPILOT")
    print("=" * 60)

    print("\nNETWORK HEALTH")
    print("-" * 60)

    health = result["health"]

    print(f"Signal Health      : {health['signal_score']:.2f}")
    print(f"Congestion Health  : {health['congestion_score']:.2f}")
    print(f"Reliability Health : {health['reliability_score']:.2f}")
    print(f"Latency Health     : {health['latency_score']:.2f}")
    print(f"Overall Health     : {health['overall_score']:.2f}")
    print(f"Status             : {health['status']}")

    print("\nANOMALY")
    print("-" * 60)

    anomaly = result["anomaly"]

    print(f"Anomaly Detected   : {anomaly['is_anomaly']}")
    print(f"Anomaly Score      : {anomaly['anomaly_score']:.6f}")

    print("\nROOT CAUSES")
    print("-" * 60)

    for index, cause in enumerate(
        result["root_causes"],
        start=1,
    ):
        print(
            f"{index}. {cause['name']} "
            f"({cause['score']:.2f})"
        )

        for evidence in cause["evidence"]:
            print(f"   - {evidence}")

    print("\nCANDIDATE ACTIONS")
    print("-" * 60)

    for index, action in enumerate(
        result["candidate_actions"],
        start=1,
    ):
        action_str = action['action'].replace('→', '->')
        print(f"{index}. {action_str}")
        print(
            f"   Throughput : "
            f"{action['predicted_throughput']:.2f} Mbps"
        )
        print(
            f"   Latency    : "
            f"{action['predicted_latency']:.2f} ms"
        )
        print(
            f"   Quality    : "
            f"{action['predicted_quality']:.2f}"
        )
        print(
            f"   Improvement: "
            f"{action['improvement']:.2f}%"
        )

    print("\nRECOMMENDED ACTION")
    print("-" * 60)

    recommended = result["recommended_action"]

    if recommended:
        print(f"Action: {recommended['action']}")
        print(
            f"Expected throughput: "
            f"{recommended['predicted_throughput']:.2f} Mbps"
        )
        print(
            f"Expected latency: "
            f"{recommended['predicted_latency']:.2f} ms"
        )
        print(
            f"Expected quality: "
            f"{recommended['predicted_quality']:.2f}"
        )
        print(
            f"Expected improvement: "
            f"{recommended['improvement']:.2f}%"
        )

    print("\nAI ENGINEER PROMPT")
    print("-" * 60)

    prompt = build_engineer_prompt(result)

    # Replace unicode arrows for Windows console compatibility
    prompt_safe = prompt.replace('→', '->')
    print(prompt_safe)

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()