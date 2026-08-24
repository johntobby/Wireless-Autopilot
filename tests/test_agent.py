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

    print(
        "=" * 70
    )

    print(
        "              WIRELESS AI AGENT"
    )

    print(
        "=" * 70
    )

    print(
        "\n1. NETWORK INSPECTION"
    )

    inspection = agent.inspect()

    for key, value in inspection.items():
        print(
            f"{key}: {value}"
        )

    print(
        "\n2. DIAGNOSIS"
    )

    diagnosis = agent.diagnose()

    print(
        f"Status: "
        f"{diagnosis['health']['status']}"
    )

    print(
        f"Confidence: "
        f"{diagnosis['confidence']}/100"
    )

    print(
        f"Primary cause: "
        f"{diagnosis['root_causes'][0]['name']}"
    )

    print(
        "\n3. BREAKPOINT"
    )

    breakpoint_result = (
        agent.find_breakpoint()
    )

    print(
        f"Threshold clients: "
        f"{breakpoint_result['threshold_clients']}"
    )

    print(
        f"Risk status: "
        f"{breakpoint_result['status']}"
    )

    print(
        "\n4. SIMULATED FIX"
    )

    recovery = agent.simulate_fix()

    print(
        f"Action: "
        f"{recovery.get('action')}"
    )

    print(
        f"Recovery status: "
        f"{recovery.get('status')}"
    )

    print(
        f"Health improvement: "
        f"{recovery.get('health_improvement')}"
    )

    print(
        "=" * 70
    )


if __name__ == "__main__":
    main()