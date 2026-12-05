"""Deterministic explanation provider for hosted demos without Ollama."""

from __future__ import annotations

from app.ai.base import AIProvider


class DeterministicProvider(AIProvider):
    """
    Fallback provider that generates structured engineering explanations
    without requiring any LLM service. Used when Ollama is unavailable
    (e.g., Streamlit Community Cloud deployment).
    """

    def generate(self, prompt: str) -> str:
        # Extract key values from the prompt using simple parsing
        # The prompt follows a strict format from build_engineer_prompt
        lines = prompt.split("\n")

        # Parse the deterministic confidence
        confidence = 75.0
        for line in lines:
            if "Confidence calculated by the Wireless Autopilot engine:" in line:
                try:
                    confidence = float(line.split(":")[-1].strip().replace("/100", ""))
                except (ValueError, IndexError):
                    pass

        # Parse health status
        health_status = "UNKNOWN"
        overall_score = 0.0
        for i, line in enumerate(lines):
            if "Status:" in line and "Overall score:" in lines[max(0, i-2)]:
                health_status = line.split(":")[-1].strip()
            if "Overall score:" in line:
                try:
                    overall_score = float(line.split(":")[-1].strip().replace("/100", ""))
                except (ValueError, IndexError):
                    pass

        # Parse primary root cause
        primary_cause = "Unknown"
        primary_score = 0.0
        in_root_cause = False
        for line in lines:
            if "ROOT-CAUSE CANDIDATES" in line:
                in_root_cause = True
                continue
            if in_root_cause and line.startswith("- "):
                parts = line[2:].split(":")
                if len(parts) >= 2:
                    primary_cause = parts[0].strip()
                    try:
                        primary_score = float(parts[1].split(";")[0].split("=")[1])
                    except (ValueError, IndexError):
                        pass
                break

        # Parse recommended action
        recommended_action = "None"
        pred_throughput = 0.0
        pred_latency = 0.0
        pred_quality = 0.0
        improvement = 0.0
        in_recommended = False
        for line in lines:
            if "RECOMMENDED ACTION" in line:
                in_recommended = True
                continue
            if in_recommended and line.startswith("Action:"):
                recommended_action = line.split(":", 1)[1].strip()
            if in_recommended and "Predicted throughput:" in line:
                try:
                    pred_throughput = float(line.split(":")[-1].strip().replace(" Mbps", ""))
                except (ValueError, IndexError):
                    pass
            if in_recommended and "Predicted latency:" in line:
                try:
                    pred_latency = float(line.split(":")[-1].strip().replace(" ms", ""))
                except (ValueError, IndexError):
                    pass
            if in_recommended and "Predicted quality:" in line:
                try:
                    pred_quality = float(line.split(":")[-1].strip())
                except (ValueError, IndexError):
                    pass
            if in_recommended and "Estimated throughput improvement:" in line:
                try:
                    improvement = float(line.split(":")[-1].strip().replace("%", ""))
                except (ValueError, IndexError):
                    pass

        # Build deterministic explanation
        explanation = f"""
1. NETWORK STATUS
The network is currently **{health_status}** with an overall health score of **{overall_score:.1f}/100**.
This classification is based on signal quality, channel congestion, transmission reliability, and latency metrics.

2. PRIMARY ROOT CAUSE
**{primary_cause}** (confidence score: {primary_score:.1f}/100)
This is the highest-scoring root cause identified by the deterministic analysis engine.

3. SUPPORTING EVIDENCE
The root cause determination is based on telemetry evidence including:
- Channel utilization, client count, and retry rates for congestion
- RSSI, SNR, and MCS for signal quality
- Retry rate and packet loss for transmission reliability
- Latency and utilization for queueing delays

4. SECONDARY CONTRIBUTORS
Additional contributing factors are present but ranked below the primary cause.
The deterministic engine evaluates all four categories and sorts by evidence-weighted scores.

5. RECOMMENDED ACTION
**{recommended_action}**
Selected by the cause-aware optimizer based on relevance to the primary root cause
and simulated outcome predictions.

6. EXPECTED IMPACT (SOFTWARE SIMULATION ESTIMATES)
- Predicted throughput: **{pred_throughput:.1f} Mbps**
- Predicted latency: **{pred_latency:.1f} ms**
- Predicted quality score: **{pred_quality:.1f}/100**
- Estimated throughput improvement: **{improvement:.1f}%**

⚠ These are software-model estimates from the what-if simulation engine,
not physical RF measurements. Actual results will vary based on
real-world conditions, interference, and hardware behavior.

7. CONFIDENCE
Diagnostic confidence: **{confidence:.2f}/100**
This value is calculated by the deterministic Wireless Autopilot engine
using primary cause separation, anomaly support, and overall health.
It is NOT generated by an LLM.

8. ENGINEERING CAVEAT
This analysis is produced by a **software prototype using simulated telemetry
and modeled outcomes**. The deterministic engines (health, anomaly, root-cause,
optimizer, prediction, breakpoint, recovery) generate all numerical results.
The explanation layer (this output) provides structured reporting only.

Real wireless hardware measurements, RF spectrum analysis, packet captures,
and controlled test environments would be required for production validation.
This system demonstrates the engineering workflow architecture, not
calibrated RF accuracy.
""".strip()

        return explanation


class DeterministicPredictiveProvider(AIProvider):
    """Deterministic fallback for predictive analysis explanations."""

    def generate(self, prompt: str) -> str:
        lines = prompt.split("\n")

        # Parse risk score and status
        risk_score = 0.0
        status = "UNKNOWN"
        horizon = "N/A"
        reasons = []

        in_trends = False
        in_reasons = False
        trend_lines = []

        for line in lines:
            if "WIRELESS TRAJECTORY" in line:
                in_trends = True
                continue
            if "FAILURE RISK" in line:
                in_trends = False
                continue
            if in_trends and line.strip().startswith("- "):
                trend_lines.append(line.strip()[2:])

            if "Risk score:" in line:
                try:
                    risk_score = float(line.split(":")[-1].strip().replace("/100", ""))
                except (ValueError, IndexError):
                    pass
            if "Status:" in line and risk_score > 0:
                status = line.split(":")[-1].strip()
            if "Estimated horizon:" in line:
                horizon = line.split(":")[-1].strip()
            if "Reasons:" in line:
                in_reasons = True
                continue
            if in_reasons and line.strip().startswith("- "):
                reasons.append(line.strip()[2:])

        trend_text = "\n".join(f"• {t}" for t in trend_lines) if trend_lines else "No trend data available."
        reasons_text = "\n".join(f"• {r}" for r in reasons) if reasons else "No specific degradation signals identified."

        explanation = f"""
1. CURRENT TRAJECTORY
{trend_text}

The simulated network shows {"degrading" if risk_score > 25 else "stable"} trends across key metrics.

2. MOST IMPORTANT DEGRADATION SIGNAL
{"Rising channel utilization and retry rates indicate increasing contention." if risk_score > 25 else "No single dominant degradation signal detected."}

3. FAILURE RISK
Risk score: **{risk_score:.0f}/100**
Status: **{status}**

This is a **prototype risk model** based on deterministic trend analysis,
not a statistically calibrated failure probability.

4. ESTIMATED HORIZON
{horizon} observations until projected failure threshold.

This horizon is a **simulation/model estimate** based on linear extrapolation
of throughput decline rate. It assumes current trends continue unchanged.

5. EARLY INTERVENTION RECOMMENDATION
{"Immediate remediation recommended: reduce client load, change channel, or improve signal conditions." if risk_score > 50 else "Monitor trends; consider proactive optimization if degradation continues."}

6. ENGINEERING CAVEAT
This predictive analysis uses **simulated telemetry and software-model trends**.
The failure risk score is a prototype heuristic, not a calibrated probability.
Real deployment requires validation against production wireless telemetry,
RF measurements, and hardware-in-the-loop testing.
""".strip()

        return explanation