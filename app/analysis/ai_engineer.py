from __future__ import annotations

from typing import Any


WIRELESS_FACTS = """
Wireless engineering constraints:

1. High channel utilization means a larger fraction of channel
   airtime is occupied. It can increase contention, deferral,
   backoff, queueing, and reduce airtime available to stations.

2. Weak RSSI and low SNR indicate poor link quality and can reduce
   the achievable modulation and coding rate.

3. High retry rates indicate transmission attempts are being repeated,
   reducing useful airtime efficiency.

4. Packet loss indicates unsuccessful delivery and can reduce
   effective application throughput.

5. High latency can result from contention, queueing,
   retransmissions, or other network conditions.

6. Do not claim that channel utilization directly weakens signal strength.

7. Do not claim that channel utilization reduces physical coverage.

8. Do not invent measurements or physical causes not represented
   in the supplied telemetry.

9. Simulation outputs are estimates from the software model and must
   not be described as real RF measurements.
""".strip()


def build_engineer_prompt(result: dict[str, Any]) -> str:
    """
    Build a controlled prompt for the AI Engineer.

    The diagnostic system is responsible for numerical analysis.
    The LLM is responsible for explanation and report generation.
    """

    health = result["health"]
    anomaly = result["anomaly"]
    causes = result["root_causes"]
    actions = result["candidate_actions"]
    recommended = result["recommended_action"]

    # Deterministic confidence calculated by our own system.
    confidence = float(result["confidence"])

    # ---------------------------------------------------------
    # ROOT-CAUSE INFORMATION
    # ---------------------------------------------------------

    cause_text = "\n".join(
        [
            (
                f"- {cause['name']}: "
                f"score={cause['score']:.2f}; "
                f"evidence={'; '.join(cause['evidence'])}"
            )
            for cause in causes
        ]
    )

    # ---------------------------------------------------------
    # WHAT-IF RESULTS
    # ---------------------------------------------------------

    action_text = "\n".join(
        [
            (
                f"- {action['action']}: "
                f"throughput={action['predicted_throughput']:.2f} Mbps, "
                f"latency={action['predicted_latency']:.2f} ms, "
                f"quality={action['predicted_quality']:.2f}, "
                f"improvement={action['improvement']:.2f}%"
            )
            for action in actions
        ]
    )

    # ---------------------------------------------------------
    # RECOMMENDED ACTION
    # ---------------------------------------------------------

    if recommended:
        recommended_text = (
            f"Action: {recommended['action']}\n"
            f"Predicted throughput: "
            f"{recommended['predicted_throughput']:.2f} Mbps\n"
            f"Predicted latency: "
            f"{recommended['predicted_latency']:.2f} ms\n"
            f"Predicted quality: "
            f"{recommended['predicted_quality']:.2f}\n"
            f"Estimated throughput improvement: "
            f"{recommended['improvement']:.2f}%"
        )
    else:
        recommended_text = "No recommended action available."

    # ---------------------------------------------------------
    # FINAL CONTROLLED PROMPT
    # ---------------------------------------------------------

    return f"""
You are the explanation and reporting layer of a wireless
systems engineering assistant.

Your job is NOT to independently invent a diagnosis.

The diagnostic system has already analyzed the wireless telemetry,
detected anomalies, evaluated possible root causes, and simulated
candidate actions.

You must explain those validated results accurately and concisely.

{WIRELESS_FACTS}

============================================================
NETWORK HEALTH
============================================================

Overall score:
{health['overall_score']:.2f}/100

Status:
{health['status']}

Signal score:
{health['signal_score']:.2f}/100

Congestion score:
{health['congestion_score']:.2f}/100

Reliability score:
{health['reliability_score']:.2f}/100

Latency score:
{health['latency_score']:.2f}/100


============================================================
ANOMALY ANALYSIS
============================================================

Anomaly detected:
{anomaly['is_anomaly']}

Isolation Forest anomaly score:
{anomaly['anomaly_score']:.6f}


============================================================
ROOT-CAUSE CANDIDATES
============================================================

{cause_text}


============================================================
CANDIDATE ACTIONS
============================================================

{action_text}


============================================================
RECOMMENDED ACTION
============================================================

{recommended_text}


============================================================
DETERMINISTIC DIAGNOSTIC CONFIDENCE
============================================================

Confidence calculated by the Wireless Autopilot engine:
{confidence:.2f}/100

IMPORTANT:
You MUST use exactly {confidence:.2f}/100 as the diagnostic
confidence.

Do NOT invent, recalculate, reinterpret, or replace this value.


============================================================
STRICT ENGINEERING RULES
============================================================

1. Use only the supplied measurements and diagnostic evidence.

2. Never invent missing measurements.

3. Never invent alternative numerical results.

4. Never change the diagnostic confidence.

5. Never claim that a simulation result is a real RF measurement.

6. Do not claim that high channel utilization directly weakens
   signal strength.

7. Do not claim that channel utilization reduces physical
   coverage.

8. Do not combine improvements from multiple candidate actions.

9. Discuss only the recommended action in the EXPECTED IMPACT
   section.

10. Clearly distinguish primary root cause from secondary
    contributors.

11. If multiple impairments are severe, explicitly state that
    the network has multiple simultaneous impairments.

12. Keep explanations technically precise and concise.

13. The highest-scoring root cause should normally be treated
    as the primary root cause unless the supplied evidence
    clearly indicates otherwise.

14. The LLM is an explanation layer, not the source of truth.
    Numerical values come from the Wireless Autopilot engine.


============================================================
OUTPUT FORMAT
============================================================

Produce exactly these sections:

1. NETWORK STATUS

2. PRIMARY ROOT CAUSE

3. SUPPORTING EVIDENCE

4. SECONDARY CONTRIBUTORS

5. RECOMMENDED ACTION

6. EXPECTED IMPACT

7. CONFIDENCE

8. ENGINEERING CAVEAT


============================================================
SECTION REQUIREMENTS
============================================================

NETWORK STATUS:
State the overall network status and briefly explain why.

PRIMARY ROOT CAUSE:
State the highest-scoring root cause and its score.

SUPPORTING EVIDENCE:
List the most important telemetry evidence supporting
the primary cause.

SECONDARY CONTRIBUTORS:
Mention other supported contributors in descending
importance.

RECOMMENDED ACTION:
State only the recommended action selected by the
optimization engine.

EXPECTED IMPACT:
Use ONLY the recommended action's predicted values.
Clearly label them as SOFTWARE SIMULATION ESTIMATES.

CONFIDENCE:
Write exactly:

Diagnostic confidence: {confidence:.2f}/100

Do not generate another confidence value.

ENGINEERING CAVEAT:
Clearly state that the system is a software prototype
using simulated telemetry and modeled outcomes, and that
real wireless hardware measurements would be required
for production validation.
""".strip()

def build_predictive_prompt(
    predictive_result: dict[str, Any],
) -> str:
    """
    Build an LLM prompt for predictive wireless analysis.
    """

    trends = predictive_result[
        "predictive_analysis"
    ]["trends"]

    prediction = predictive_result[
        "predictive_analysis"
    ]["failure_prediction"]

    trend_text = "\n".join(
        [
            (
                f"- {metric}: "
                f"{values['start']} → "
                f"{values['end']} "
                f"({values['direction']}, "
                f"rate={values['rate_per_step']})"
            )
            for metric, values in trends.items()
        ]
    )

    reasons = "\n".join(
        [
            f"- {reason}"
            for reason in prediction["reasons"]
        ]
    )

    return f"""
You are the predictive analysis layer of a wireless
systems engineering assistant.

The software system has already calculated the trends
and failure risk.

Do NOT invent numbers.

WIRELESS TRAJECTORY
-------------------
{trend_text}

FAILURE RISK
------------
Risk score:
{prediction['risk_score']}/100

Status:
{prediction['status']}

Estimated horizon:
{prediction['horizon_steps']} observations

Reasons:
{reasons}

Explain:

1. CURRENT TRAJECTORY
2. MOST IMPORTANT DEGRADATION SIGNAL
3. FAILURE RISK
4. ESTIMATED HORIZON
5. EARLY INTERVENTION RECOMMENDATION
6. ENGINEERING CAVEAT

Rules:
- Use only the supplied values.
- Do not invent additional measurements.
- Do not claim that the failure prediction is a
  statistically calibrated probability.
- Describe the horizon as a simulation/model estimate.
- Keep the explanation technically precise.
""".strip()