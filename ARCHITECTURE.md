
# 🏗️ Wireless Autopilot — System Architecture

## 1. Overview

Wireless Autopilot is a software prototype for automated wireless-network diagnostics, optimization, predictive analysis, failure simulation, and recovery validation.

The architecture separates:

1. Deterministic wireless engineering logic
2. Machine-learning anomaly detection
3. Optimization and simulation
4. Predictive analysis
5. Controlled AI-agent operations
6. Natural-language AI explanation
7. Interactive visualization

The local LLM is an explanation and reasoning interface around validated engineering results. It is not treated as the source of truth for telemetry measurements or deterministic numerical calculations.

---

# 2. High-Level Architecture

```text
                         ┌───────────────────────┐
                         │  Wireless Telemetry   │
                         │  CSV / Simulation     │
                         └───────────┬───────────┘
                                     │
                                     ▼
                         ┌───────────────────────┐
                         │   Health Engine       │
                         │                       │
                         │ Signal                 │
                         │ Congestion             │
                         │ Reliability            │
                         │ Latency                │
                         │ Overall Health         │
                         └───────────┬───────────┘
                                     │
                    ┌────────────────┴────────────────┐
                    │                                 │
                    ▼                                 ▼
          ┌───────────────────┐             ┌───────────────────┐
          │ Anomaly Detection │             │ Root-Cause Engine │
          │                   │             │                   │
          │ Isolation Forest  │             │ Evidence-based    │
          │ anomaly score     │             │ diagnosis         │
          └─────────┬─────────┘             └─────────┬─────────┘
                    │                                 │
                    └────────────────┬────────────────┘
                                     ▼
                         ┌───────────────────────┐
                         │ Cause-Aware Optimizer │
                         │                       │
                         │ Candidate actions     │
                         │ Relevance scoring     │
                         │ What-if simulation     │
                         └───────────┬───────────┘
                                     │
                  ┌──────────────────┼──────────────────┐
                  │                  │                  │
                  ▼                  ▼                  ▼
          ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
          │ Trend Engine │   │  Breakpoint  │   │  Recovery    │
          │              │   │    Search    │   │  Simulation  │
          │ Time-series  │   │              │   │              │
          │ degradation  │   │ Binary-style │   │ Before/after │
          │ analysis     │   │ threshold     │   │ validation   │
          └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
                 │                  │                  │
                 └──────────────────┼──────────────────┘
                                    ▼
                         ┌───────────────────────┐
                         │ Controlled AI Agent   │
                         │                       │
                         │ Inspect               │
                         │ Diagnose              │
                         │ Find Breakpoint       │
                         │ Simulate Fix          │
                         └───────────┬───────────┘
                                     │
                                     ▼
                         ┌───────────────────────┐
                         │ Local LLM Explanation │
                         │                       │
                         │ Engineering summary   │
                         │ Diagnostic explanation│
                         │ Caveats               │
                         └───────────┬───────────┘
                                     │
                                     ▼
                         ┌───────────────────────┐
                         │    Streamlit UI       │
                         │                       │
                         │ Dashboard             │
                         │ Chaos Lab             │
                         │ Predictive Analysis   │
                         │ Recovery Validation   │
                         │ Recruiter Demo        │
                         └───────────────────────┘
````

---

# 3. Data Flow

The primary diagnostic data flow is:

```text
Telemetry
   ↓
Health Calculation
   ↓
Anomaly Detection
   ↓
Root-Cause Analysis
   ↓
Candidate Actions
   ↓
Action Ranking
   ↓
What-If Simulation
   ↓
Recommended Action
```

The predictive flow is:

```text
Telemetry Timeline
      ↓
Trend Calculation
      ↓
Trend Direction
      ↓
Failure-Risk Model
      ↓
Estimated Horizon
```

The recovery flow is:

```text
Failed State
      ↓
Recommended Action
      ↓
Simulated Action
      ↓
Post-Fix State
      ↓
Recalculate Health
      ↓
Recovery Classification
```

The AI-agent flow is:

```text
User / Dashboard
       ↓
WirelessAgent
       ↓
Controlled Tools
       ├── inspect_network()
       ├── diagnose_network()
       ├── find_network_breakpoint()
       └── simulate_recommended_fix()
       ↓
Validated Engineering Results
       ↓
LLM Explanation
```

---

# 4. Project Layer Architecture

The project is divided into several logical layers.

```text
app/
│
├── data/
│   └── Telemetry & failure simulation
│
├── models/
│   └── Machine-learning models
│
├── analysis/
│   └── Deterministic engineering analysis
│
├── ai/
│   └── Controlled agent + LLM integration
│
├── autopilot.py
│   └── Main orchestration layer
│
├── demo.py
│   └── Complete demonstration workflow
│
└── ui/
    └── Streamlit application
```

---

# 5. Data Layer

## `app/data/generator.py`

Responsible for generating simulated wireless telemetry.

The telemetry represents fields such as:

* Band
* Channel
* Bandwidth
* Clients
* RSSI
* SNR
* Channel utilization
* Retry rate
* Packet loss
* Throughput
* Latency
* MCS

The generated dataset provides the initial input to the analysis pipeline.

---

## `app/data/timeline.py`

Creates a time-series simulation from wireless telemetry.

The simulator deliberately creates a degradation trajectory so the predictive system can observe changes over time.

Example trajectory:

```text
Utilization: 66% → 98%
Retry Rate : 1.7% → 13.7%
Throughput : 76.5 → 26.8 Mbps
Latency    : 21.3 → 49.3 ms
```

This is a controlled software simulation rather than a real wireless trace.

---

## `app/data/chaos.py`

Provides controlled failure injection.

Supported scenarios include:

```text
NORMAL
CHANNEL CONGESTION
WEAK SIGNAL
INTERFERENCE
AP OVERLOAD
ROAMING EVENT
MIXED FAILURE
```

Each scenario modifies telemetry to represent a particular degradation pattern.

---

# 6. Machine Learning Layer

## `app/models/anomaly.py`

Contains the anomaly-detection implementation.

The project uses an **Isolation Forest** model to identify telemetry observations that differ significantly from normal patterns.

The anomaly subsystem produces:

```text
is_anomaly
anomaly_score
```

The model is not used as the sole decision-maker.

Its output becomes one input into the broader diagnostic system.

---

## `app/models/train_anomaly.py`

Responsible for training the anomaly model from the available telemetry dataset.

The training workflow is:

```text
Telemetry Dataset
       ↓
Feature Selection
       ↓
Isolation Forest
       ↓
Trained Model
       ↓
Saved Model
```

---

# 7. Health Analysis Layer

## `app/analysis/health.py`

Calculates the health of the wireless network.

The health engine evaluates separate dimensions:

```text
Signal
Congestion
Reliability
Latency
```

These are combined into an overall health result.

Output:

```text
Signal score
Congestion score
Reliability score
Latency score
Overall score
Status
```

Possible states include:

```text
HEALTHY
DEGRADED
CRITICAL
```

The health engine is deterministic.

---

# 8. Root-Cause Analysis Layer

## `app/analysis/root_cause.py`

The root-cause engine evaluates likely wireless problems using telemetry evidence.

Example categories:

```text
Channel Congestion
Weak Signal / RF Quality
Transmission Reliability
Latency / Queueing
```

A root-cause result contains:

```text
Cause
Score
Evidence
```

Example:

```text
Weak Signal / RF Quality
Score: 98

Evidence:
- Very weak RSSI
- Poor SNR
- Low MCS
```

The goal is to make the decision explainable rather than returning a black-box label.

---

# 9. Optimization Layer

## `app/analysis/optimizer.py`

The optimizer generates candidate remediation actions.

The optimization workflow is:

```text
Telemetry
   ↓
Detected Root Cause
   ↓
Generate Relevant Actions
   ↓
Calculate Relevance
   ↓
Simulate Outcomes
   ↓
Rank Actions
   ↓
Best Action
```

A candidate action contains predicted values such as:

```text
Predicted throughput
Predicted latency
Predicted quality
Estimated improvement
Relevance score
Rationale
```

The optimizer therefore considers both:

1. How appropriate the action is for the root cause.
2. What the simulated outcome looks like.

---

# 10. Confidence Layer

## `app/analysis/confidence.py`

Provides deterministic diagnostic confidence.

The confidence value is calculated by the software analysis pipeline rather than generated by the LLM.

Example:

```text
Diagnostic confidence:
75.28 / 100
```

This separation is intentional.

```text
Deterministic Engine
        ↓
Numerical Confidence

LLM
        ↓
Natural-Language Explanation
```

---

# 11. Trend Analysis Layer

## `app/analysis/trend.py`

Calculates the trajectory of important wireless metrics.

Tracked metrics include:

```text
Channel utilization
Retry rate
Throughput
Latency
```

For each metric the trend engine calculates:

```text
Start value
End value
Change
Rate per step
Direction
```

Example:

```text
Throughput
76.50 → 26.78 Mbps
Direction: DECREASING

Latency
21.35 → 49.35 ms
Direction: INCREASING
```

---

# 12. Predictive Analysis Layer

## `app/analysis/predictive.py`

Combines multiple trends into a simulated failure-risk assessment.

The prediction system looks for signals such as:

```text
High channel utilization
Increasing utilization
High retry rate
Increasing retries
Declining throughput
High latency
Increasing latency
```

The result includes:

```text
Risk score
Status
Estimated horizon
Reasons
```

Possible states include:

```text
STABLE
DEGRADING
HIGH RISK
FAILURE IMMINENT
```

This is a prototype risk model and is not intended to represent a calibrated probability of real-world failure.

---

# 13. Failure Threshold Layer

## `app/analysis/breakpoint.py`

The breakpoint system searches for the minimum client load above the current state that causes the configured critical-degradation condition.

A binary-search-style approach is used.

Conceptually:

```text
Current + 1
      ↓
Candidate Load
      ↓
Simulate
      ↓
Critical?
   /       \
 No         Yes
 ↓           ↓
Increase    Reduce
range       range
      ↓
Minimum failing load
```

This provides:

```text
Current clients
Failure threshold
Additional clients required
Health at threshold
Utilization
Retry rate
Throughput
Latency
Search iterations
```

This feature is intended as a software-based test and capacity-analysis technique.

---

# 14. Recovery Layer

## `app/analysis/recovery.py`

The recovery engine evaluates what happens after applying the recommended action.

Workflow:

```text
Failed Network
      ↓
Recommended Action
      ↓
Simulated Action
      ↓
Post-Fix Metrics
      ↓
Recalculate Health
      ↓
Compare Before / After
```

The recovery engine calculates:

```text
Health improvement
Throughput improvement
Latency improvement
Quality improvement
```

Recovery is classified as:

```text
STRONG RECOVERY
PARTIAL RECOVERY
NO MEANINGFUL RECOVERY
```

The result is explicitly a simulation.

---

# 15. Autopilot Orchestration Layer

## `app/autopilot.py`

This is the core orchestration layer for a single wireless state.

The current-state Autopilot pipeline is:

```text
Telemetry Row
     ↓
Health
     ↓
Anomaly
     ↓
Root Cause
     ↓
Cause-Aware Actions
     ↓
Recommended Action
     ↓
Diagnostic Confidence
```

The Autopilot returns a structured result containing:

```text
Telemetry
Health
Anomaly
Root Causes
Candidate Actions
Recommended Action
Confidence
```

The same module also supports predictive Autopilot execution over a time-series.

---

# 16. Controlled AI Agent

## `app/ai/tools.py`

Defines the safe engineering operations exposed to the AI layer.

Available tools:

```text
inspect_network()
diagnose_network()
find_network_breakpoint()
simulate_recommended_fix()
```

These are controlled functions with known inputs and outputs.

The system does not allow the model to execute arbitrary Python code.

---

## `app/ai/agent.py`

Provides the `WirelessAgent`.

The agent can perform individual operations:

```text
inspect()
diagnose()
find_breakpoint()
simulate_fix()
```

It can also run the complete mission:

```text
full_analysis()
```

The full mission combines:

```text
Inspection
Diagnosis
Breakpoint
Recovery Simulation
Engineering Summary
```

---

# 17. LLM Explanation Layer

## `app/ai/engineer.py`

Connects the validated engineering results to the natural-language explanation provider.

Its role is to transform structured diagnostic information into an engineering-oriented report.

---

## `app/ai/ollama_provider.py`

Provides the local-model interface.

The local lightweight Qwen model is used for natural-language generation.

---

## `app/ai/openai_provider.py`

Contains the optional OpenAI provider implementation.

The architecture therefore separates the provider from the engineering logic.

```text
AI Engineer
    │
    ├── Local Provider
    │
    └── Optional External Provider
```

The core diagnostic system does not depend on the LLM for numerical calculations.

---

# 18. AI Trust Boundary

One of the main architectural decisions is the separation between deterministic engineering logic and generative AI.

```text
                 TELEMETRY
                     │
                     ▼
        ┌────────────────────────┐
        │ Deterministic Engines  │
        │                        │
        │ Health                 │
        │ Anomaly                │
        │ Root Cause             │
        │ Optimization           │
        │ Prediction             │
        │ Recovery               │
        └────────────┬───────────┘
                     │
                     │ validated results
                     ▼
        ┌────────────────────────┐
        │ Local LLM              │
        │                        │
        │ Explain                │
        │ Summarize              │
        │ Translate to engineer  │
        │ language               │
        └────────────┬───────────┘
                     │
                     ▼
                 User
```

This provides a clear boundary:

### Deterministic layer

Responsible for:

* Measurements
* Scores
* Predictions
* Simulation
* Thresholds
* Recommendations

### AI layer

Responsible for:

* Explanation
* Summarization
* Engineering narrative
* Natural-language interaction

---

# 19. Demo Layer

## `app/demo.py`

Provides the complete recruiter demonstration.

The demo performs:

```text
Normal telemetry
      ↓
AP Overload injection
      ↓
Wireless Agent
      ↓
Diagnosis
      ↓
Breakpoint
      ↓
Recommended Action
      ↓
Recovery Simulation
      ↓
Engineering Summary
```

This provides a deterministic, repeatable demonstration scenario.

---

# 20. User Interface Layer

## `app/ui/dashboard.py`

The Streamlit dashboard is the primary user interface.

Main sections:

```text
Executive Network Summary
Live Simulation State
Engineering Actions
Full Recruiter Demo
AI Engineering Mission
Autopilot Diagnosis
Recovery Validation
Predictive Wireless Analysis
Chaos Lab
Network Breakpoint
```

The dashboard uses session state to preserve analysis results across Streamlit reruns.

---

# 21. Testing Architecture

The project contains isolated tests for major subsystems.

```text
tests/
│
├── test_health.py
├── test_anomaly.py
├── test_root_cause.py
├── test_optimizer.py
├── test_autopilot.py
├── test_timeline.py
├── test_predictive.py
├── test_chaos.py
├── test_breakpoint.py
├── test_recovery.py
├── test_agent.py
├── test_full_agent.py
└── test_all.py
```

The master regression test:

```powershell
python -m tests.test_all
```

validates the major components together.

Expected result:

```text
======================================================================
ALL WIRELESS AUTOPILOT TESTS PASSED
======================================================================
```

---

# 22. End-to-End Engineering Workflow

The complete system can be represented as:

```text
                    ┌───────────────┐
                    │   Telemetry   │
                    └───────┬───────┘
                            │
                            ▼
                    ┌───────────────┐
                    │ Health Engine │
                    └───────┬───────┘
                            │
                 ┌──────────┴──────────┐
                 ▼                     ▼
           Anomaly Model          Root Cause
                 │                     │
                 └──────────┬──────────┘
                            ▼
                    Cause-Aware
                      Optimizer
                            │
                ┌───────────┼───────────┐
                ▼           ▼           ▼
             What-If     Predictive  Breakpoint
             Model       Analysis    Search
                │           │           │
                └───────────┼───────────┘
                            ▼
                     Recommended
                        Action
                            │
                            ▼
                    Recovery Model
                            │
                            ▼
                    AI Engineering
                       Summary
                            │
                            ▼
                      Streamlit UI
```

---

# 23. Example Scenario

Consider a simulated network with:

```text
RSSI                = -84.8 dBm
SNR                 = 0.5 dB
Clients             = 58
Utilization         = 87.54%
Retry Rate          = 18.45%
Packet Loss         = 3.05%
Throughput          = 27.89 Mbps
Latency             = 36.29 ms
```

The system may produce:

```text
Network Status:
CRITICAL

Primary Root Cause:
Weak Signal / RF Quality

Recommended Action:
Roam client to stronger AP

Simulated Throughput Improvement:
28%

Diagnostic Confidence:
75.28/100
```

These are simulation results from the project's deterministic analysis pipeline.

---

# 24. Failure Simulation Workflow

The Chaos Lab can inject:

```text
AP OVERLOAD
```

resulting in changes such as:

```text
Clients        ↑
Utilization    ↑
Retry Rate     ↑
Latency        ↑
Throughput     ↓
```

The modified state is then passed through the same Autopilot pipeline.

This creates a repeatable test workflow:

```text
Failure Injection
       ↓
Detection
       ↓
Diagnosis
       ↓
Optimization
       ↓
Prediction
       ↓
Recovery Simulation
```

---

# 25. Design Principles

The project follows several design principles.

## Deterministic First

Numerical engineering outputs are generated by deterministic analysis modules.

## Explainability

Diagnostic decisions are accompanied by evidence.

## Cause-Aware Decisions

Remediation is selected according to the diagnosed problem.

## Simulation Before Action

Candidate actions are evaluated in software before being presented as recommendations.

## AI as an Explanation Layer

The LLM is not responsible for inventing telemetry values or numerical results.

## Controlled AI Operations

The AI agent only has access to predefined engineering functions.

## Explicit Simulation Boundaries

Simulation results are clearly distinguished from real wireless measurements.

---

# 26. Current Limitations

The current system is software-based and does not directly interact with physical wireless infrastructure.

It does not currently provide direct measurement of:

* RF propagation
* Real spectrum occupancy
* Antenna behavior
* Physical interference
* Real packet captures
* AP controller state
* Client roaming events
* Real hardware performance

The system therefore demonstrates the **software architecture and engineering workflow**, rather than claiming production RF accuracy.

---

# 27. Future Architecture

A future hardware-integrated system could replace the simulated telemetry layer with real wireless sources.

```text
                 REAL WIRELESS NETWORK
                         │
              ┌──────────┴──────────┐
              ▼                     ▼
        AP / Controller        RF / Spectrum
            APIs                Measurement
              │                     │
              └──────────┬──────────┘
                         ▼
                 Telemetry Adapter
                         │
                         ▼
                 Wireless Autopilot
                         │
           ┌─────────────┼─────────────┐
           ▼             ▼             ▼
       Diagnose      Optimize       Predict
           │             │             │
           └─────────────┼─────────────┘
                         ▼
                    Engineering
                      Decision
```

Potential future integrations include:

* AP/controller REST APIs
* SNMP
* Streaming telemetry
* Packet capture systems
* RF/spectrum measurements
* Wireless test platforms such as LANforge

---

# 28. Engineering Value

Wireless Autopilot is intended to demonstrate a complete engineering decision-support workflow:

```text
Measure
   ↓
Detect
   ↓
Diagnose
   ↓
Explain
   ↓
Predict
   ↓
Recommend
   ↓
Simulate
   ↓
Validate
```

The primary value is not simply the use of AI or machine learning.

The main goal is to show how these technologies can be combined with deterministic wireless engineering logic to create a more structured troubleshooting and testing workflow.

---

# 29. Interview Explanation

A concise architectural explanation is:

> "Wireless Autopilot starts with simulated wireless telemetry and passes it through deterministic health, anomaly, and root-cause engines. The diagnosed cause is then used by a cause-aware optimizer to evaluate remediation actions through a what-if model. A separate trend engine handles degradation prediction, while a breakpoint module identifies the minimum simulated load that crosses a critical boundary. Recovery simulation then evaluates the recommended action. Finally, a controlled AI agent can orchestrate these engineering tools, while a local LLM provides natural-language explanation. Streamlit exposes the entire workflow through an interactive dashboard."

---

# 30. Important Engineering Caveat

All currently generated telemetry, predictions, optimization outcomes, failure thresholds, and recovery values are software-model results.

They should not be presented as measurements from real wireless hardware.

Production deployment would require validation against:

* Real AP telemetry
* Real client behavior
* RF measurements
* Controlled wireless test environments
* Packet captures
* Hardware-in-the-loop testing

---

## Final Architecture Summary

```text
              WIRELESS AUTOPILOT
                       │
                       ▼
                 TELEMETRY
                       │
                       ▼
               DETERMINISTIC CORE
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
      HEALTH        ANOMALY       ROOT CAUSE
        │              │              │
        └──────────────┼──────────────┘
                       ▼
                 OPTIMIZATION
                       │
            ┌──────────┼──────────┐
            ▼          ▼          ▼
         WHAT-IF     PREDICT    BREAKPOINT
            │          │          │
            └──────────┼──────────┘
                       ▼
                    RECOVERY
                       │
                       ▼
                 AI ENGINEER
                       │
                       ▼
                  STREAMLIT
```

**Core principle:**

> **Deterministic wireless engineering logic produces the evidence and numbers; AI provides controlled orchestration and explanation.**

```

That is the complete architecture document, aligned with the modules and workflow you've actually implemented.
```
