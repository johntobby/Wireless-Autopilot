import pandas as pd

from app.ai.engineer import AIEngineer
from app.ai.ollama_provider import OllamaProvider
from app.autopilot import run_autopilot


def main() -> None:
    df = pd.read_csv("data/wifi_telemetry.csv")

    row = df.sort_values(
        "quality_score",
        ascending=True,
    ).iloc[0]

    result = run_autopilot(row)

    provider = OllamaProvider(model="qwen3:0.6b")
    engineer = AIEngineer(provider)

    print("=" * 70)
    print("             AI WIRELESS ENGINEER")
    print("=" * 70)

    diagnosis = engineer.diagnose(result)

    print()
    print(diagnosis)

    print()
    print("=" * 70)


if __name__ == "__main__":
    main()