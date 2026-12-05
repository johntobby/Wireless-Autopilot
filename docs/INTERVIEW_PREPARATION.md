# Wireless Autopilot — Interview Preparation

**Date:** 2026-12-04  
**Project:** Wireless Autopilot  
**Target Deadline:** December 5, 2026

---

## A. 60-Second Project Explanation

> "Wireless Autopilot is a software prototype for automated wireless network diagnostics and decision support. It takes simulated wireless telemetry—RSSI, SNR, channel utilization, retry rates, packet loss, throughput, latency—and passes it through a deterministic engineering pipeline: health scoring, Isolation Forest anomaly detection, evidence-based root-cause analysis, cause-aware optimization with what-if simulation, failure threshold breakpoint search, and recovery validation. A controlled AI agent orchestrates these tools, and a local LLM provides natural-language explanations—but all numerical results come from deterministic engines, not the LLM. The Streamlit dashboard exposes the full workflow including a Wireless Chaos Lab for failure injection, predictive degradation analysis, and a one-click recruiter demo. It's a simulation platform, not a hardware controller—real deployment would need AP controller APIs, SNMP telemetry, and RF validation."

---

## B. Technical Deep-Dive Answers

### 1. Why Isolation Forest for anomaly detection?

**Answer:** Isolation Forest is ideal for wireless telemetry because:
- **Unsupervised:** No labeled anomaly data needed—normal network behavior is the majority class.
- **Handles multi-dimensional features:** Our 9 features (RSSI, SNR, utilization, retries, loss, MCS, throughput, latency, clients) have complex non-linear relationships that Isolation Forest captures via random feature splits.
- **Fast inference:** O(log n) per sample with few trees—suitable for real-time dashboards.
- **Robust to outliers:** The algorithm *is* the outlier detector; it doesn't assume Gaussian distributions.
- **Contamination parameter:** We set `contamination=0.05` expecting ~5% anomalies in wireless networks, matching operational reality.

*Why not alternatives?* One-Class SVM needs kernel tuning and scales poorly. Autoencoders need more data and training time. Statistical thresholds (e.g., 3σ) fail on correlated wireless features.

---

### 2. How is wireless network health calculated?

**Answer:** Four weighted dimensions combined into an overall score [0–100]:

| Dimension | Formula | Weight |
|-----------|---------|--------|
| **Signal** | `(RSSI + 85) / 40 * 100 * 0.6 + SNR/40 * 100 * 0.4` | 25% |
| **Congestion** | `100 - channel_utilization_pct` | 30% |
| **Reliability** | `100 - (min(retry_rate*3, 100)*0.65 + min(packet_loss*8, 100)*0.35)` | 25% |
| **Latency** | `100 - (latency_ms - 5) / 95 * 100` | 20% |

**Status thresholds:** HEALTHY ≥ 80, DEGRADED ≥ 60, CRITICAL < 60.

All scores clamped to [0, 100]. The weights reflect wireless engineering priorities: congestion and signal dominate.

---

### 3. How are root causes identified?

**Answer:** Four diagnostic categories, each with weighted evidence rules:

1. **Channel Congestion** — utilization thresholds (90/80/65%), client density (50/35/25), retry rates (12/7%)
2. **Weak Signal / RF Quality** — RSSI (-82/-75/-68 dBm), SNR (5/12/18 dB), MCS (≤3/≤5)
3. **Transmission Reliability** — retry rate (15/10/7%), packet loss (3/1.5/0.5%)
4. **Latency / Queueing** — latency (45/35/25 ms), utilization ≥75% adds queueing evidence

Each cause accumulates a score [0–100] with clamping. Results sorted descending. Evidence strings are telemetry-grounded (e.g., "Very high channel utilization (87.5%)"), not invented.

**Primary vs. secondary:** Highest score = primary. Separation margin used by confidence engine.

---

### 4. Why cause-aware optimization matters?

**Answer:** Traditional optimizers pick the action with the highest *predicted improvement*. Wireless networks need *cause-appropriate* actions:

- **Weak Signal** → Roam to stronger AP (relevance 95), not channel change (50)
- **Channel Congestion** → Change channel (90) or reduce clients (85), not roam (30)
- **Transmission Reliability** → Roam (85) or change channel (80), not just reduce clients
- **Latency** → Reduce clients (85) or change channel (75)

The optimizer scores: `final_score = relevance * 0.7 + improvement * 0.3`. Relevance is dynamic—adapts to current telemetry (e.g., channel change less relevant if utilization <30%).

This prevents recommending "change channel 21→149" when the real problem is "client is at -85 dBm RSSI and needs to roam."

---

### 5. How does what-if simulation work?

**Answer:** `simulate_action(row, action_category, primary_cause)` applies deterministic multipliers to current metrics:

| Action | Throughput | Latency | Quality | Example |
|--------|------------|---------|---------|---------|
| channel_change | ×1.15 | ×0.90 | +6 | Band-aware alternate channel |
| reduce_clients | ×(1 + Δ×0.012) | ×max(0.75, 1-Δ×0.012) | +Δ×0.3 | Offload 10 clients |
| reduce_bandwidth | ×0.88 | ×1.05 | — | 160→80 or 80→40 MHz |
| roam_stronger_ap | ×1.30 | ×0.85 | +18 | Simulate better RSSI/SNR |
| improve_position | ×1.25 | ×0.88 | +14 | Client moves closer to AP |

**Critical:** Results are labeled "SOFTWARE SIMULATION ESTIMATES" — never presented as RF measurements. Bounded: quality clamped [0, 100], throughput ≥ 1 Mbps.

---

### 6. How does breakpoint search work?

**Answer:** Binary search for minimum additional client load causing critical degradation:

1. Start: `low = current_clients + 1`, `high = max(current+100, current×3)`
2. Check if `high` even triggers critical — if not, return "no threshold found"
3. While `low < high`:
   - `mid = (low + high) // 2`
   - Simulate client load `mid` via `simulate_client_load()` (adds utilization, retries, loss, reduces throughput, increases latency)
   - If `is_critical(mid)`: `high = mid` else `low = mid + 1`
4. Return `threshold_clients = low` with full metrics at threshold

**Critical definition:** `health.status == "CRITICAL" OR utilization ≥ 90% OR retries ≥ 12% OR latency ≥ 45ms`

---

### 7. How is recovery validated?

**Answer:** `simulate_recovery(failed_row, recommended_action, primary_cause)`:

1. Capture **before** state: health, throughput, latency, quality
2. Run `simulate_action()` with the recommended action's category
3. Create **after** row with predicted metrics
4. Recalculate health on after row
5. Compute deltas: throughput %, latency %, quality Δ, health Δ
6. Classify:
   - **STRONG RECOVERY:** health Δ ≥ 15 AND (throughput ↑ OR latency ↓)
   - **PARTIAL RECOVERY:** health Δ > 5 AND (throughput ↑ OR latency ↓ OR quality ↑)
   - **NO MEANINGFUL RECOVERY:** otherwise

---

### 8. Why separate deterministic analysis from LLM explanations?

**Answer:** Architectural trust boundary:

```
Deterministic Layer (source of truth)
├── Health Engine          → Numerical scores
├── Anomaly Detection      → anomaly_score, is_anomaly
├── Root Cause             → cause scores + evidence
├── Optimizer              → ranked actions + predictions
├── Breakpoint Search      → threshold clients
├── Recovery Simulation    → before/after deltas
└── Confidence Engine      → deterministic confidence

LLM Layer (explanation only)
├── Receives validated results
├── Generates human-readable report
├── MUST use supplied confidence value
├── MUST label simulations as estimates
└── CANNOT invent measurements
```

**Benefits:** Reproducibility, auditability, no hallucinated metrics, cloud-deployable without GPU/LLM.

---

### 9. What the current system cannot do

| Limitation | Honest Statement |
|------------|------------------|
| Real hardware control | No AP/controller APIs, no SNMP, no config push |
| Real RF measurements | Simulated telemetry only; no spectrum analysis, no packet captures |
| Calibrated probabilities | Anomaly scores, confidence, failure risk are prototype heuristics |
| Production deployment | Requires validation in RF test chambers with real APs/clients |
| Multi-AP roaming logic | Single AP model; no controller-assisted roaming |
| Client behavior modeling | Synthetic clients, no real 802.11 state machines |
| Regulatory compliance | No DFS, no EIRP limits, no regional channel plans |

---

## C. 20+ Technical Interview Questions & Answers

### Python & Software Engineering

**Q1. How do you handle missing telemetry fields in the autopilot pipeline?**
> Added `_validate_telemetry_row()` in `autopilot.py` that checks 14 required fields and raises `ValueError` with specific missing field names. Fail-fast prevents cryptic KeyErrors downstream.

**Q2. Why use dataclasses for result objects instead of dicts?**
> Type safety, IDE autocomplete, immutability options, self-documenting schemas. E.g., `HealthResult`, `SimulationResult`, `RecoveryResult` all use `@dataclass` with explicit fields.

**Q3. How do you ensure reproducibility in the ML and simulation pipelines?**
> Fixed seeds: `random_state=42` in Isolation Forest, `random.seed(42)`/`np.random.seed(42)` in telemetry generator. Binary search in breakpoint is deterministic. All what-if multipliers are fixed constants.

**Q4. What's your approach to dependency management for deployment?**
> Minimal `requirements.txt` (8 core deps vs original 65). Removed unused: matplotlib, plotly, pydeck, torch, uvicorn, etc. Optional: `ollama` with graceful fallback. Pin versions for reproducibility.

---

### Machine Learning

**Q5. How did you choose Isolation Forest hyperparameters?**
> `n_estimators=200` (balance stability/speed), `contamination=0.05` (wireless anomaly expectation), `random_state=42` (reproducibility). Trained on 1000 synthetic samples with 9 features. No feature scaling needed—Isolation Forest is scale-invariant.

**Q6. How would you evaluate the anomaly detector without ground truth?**
> Synthetic data has no labels. In production: inject known failures (Chaos Lab scenarios), measure detection rate. Track false positive rate on known-healthy periods. Use precision@k on expert-reviewed samples.

**Q7. What if the anomaly model drifts in production?**
> Retrain weekly on rolling window of recent telemetry. Monitor anomaly score distribution shift (KS test). A/B test new model vs current. Version models with joblib + metadata.

---

### Wireless Networking

**Q8. Why doesn't channel change improve RSSI?**
> Channel change affects *co-channel interference* and *contention*, not physical signal propagation. RSSI is distance/attenuation/path loss dependent. The optimizer rationale explicitly avoids this misconception.

**Q9. Explain the relationship between retry rate, packet loss, and throughput.**
> Retries consume airtime → reduce capacity for new frames. Packet loss = frames that failed after max retries. Both reduce *goodput* (application throughput). Our generator models: `retry_rate = f(SNR, utilization)`, `packet_loss = f(retry_rate, SNR)`, `throughput = theoretical × (1-util/125) × (1-loss/100)`.

**Q10. What's the difference between 2.4/5/6 GHz channel selection in your optimizer?**
> `_channel_for_band()` returns band-appropriate alternates:
> - 2.4 GHz: [1, 6, 11] (only non-overlapping)
> - 5 GHz: [36, 44, 48, 149, 157, 161] (non-DFS)
> - 6 GHz: [5, 21, 37, 53, 69, 85]
> Picks channel farthest from current to maximize separation.

---

### Algorithms & System Design

**Q11. Why binary search for breakpoint instead of linear scan?**
> Client load range up to ~300. Binary search: O(log n) ≈ 8 iterations vs O(n) ≈ 300. Each iteration runs health calculation. Search terminates when `low == high`. Handles "no threshold found" by testing upper bound first.

**Q12. How does the confidence formula work?**
> `confidence = primary_score*0.45 + anomaly_support*0.25 + separation*0.15 + overall_health*0.15`
> - `primary_score`: root cause evidence weight
> - `anomaly_support`: 100 if anomaly detected else 40
> - `separation`: primary - secondary cause score
> - `overall_health`: network health context
> Clamped [0, 100]. No LLM involved.

**Q13. How would you scale this to 10,000 APs?**
> - Telemetry ingestion: Kafka/Spark Streaming from AP controllers
> - Feature store: Redis/Feast for real-time features
> - Model serving: Triton/ONNX for Isolation Forest inference
> - Parallel per-AP pipelines: Ray or Kubernetes jobs
> - Results to time-series DB (InfluxDB/TimescaleDB)
> - Dashboard: Grafana or custom Streamlit with caching

---

### AI Agents & LLM Integration

**Q14. How do you prevent the LLM from hallucinating metrics?**
> Strict prompt engineering: `build_engineer_prompt()` injects all values as text, includes `IMPORTANT: You MUST use exactly {confidence:.2f}/100`. `WIRELESS_FACTS` enumerates constraints (e.g., "Do not claim channel utilization directly weakens signal"). Deterministic fallback provider parses prompt and reconstructs from known structure.

**Q15. What happens if Ollama is down in production?**
> `create_ai_provider()` tries Ollama first, catches any exception, returns `DeterministicProvider()`. Dashboard shows "📝 Generate Engineering Explanation" button that works either way. No user-facing error.

**Q16. How do you test the AI explanation layer?**
> Unit test: feed known `run_autopilot` output to `DeterministicProvider`, verify output sections exist, confidence matches, no invented numbers. Integration test: same with Ollama (CI container). LLM output validated by parsing section headers.

---

### Simulation & Testing

**Q17. How do you validate the what-if simulation model?**
> Currently: internal consistency (predicted quality ∈ [0,100], throughput ≥ 1). Future: compare against LANforge traffic generator in RF chamber. A/B test recommended action vs random action on real network.

**Q18. What's the difference between predictive trends and breakpoint search?**
> **Trends:** Time-series linear regression (np.polyfit) on 30-step timeline → direction, rate, horizon. **Breakpoint:** Binary search on *client load* dimension at *single time point* → minimum load for critical state. Different axes: time vs load.

**Q19. How does the Chaos Lab integrate with the diagnostic pipeline?**
> `apply_chaos_scenario(row, scenario)` returns modified `pd.Series`. Passed to `run_autopilot()` same as normal telemetry. Dashboard shows before/after comparison. All 7 scenarios produce distinct telemetry signatures that the root cause engine correctly identifies.

**Q20. What edge cases does the test suite cover?**
> - Empty telemetry (handled in dashboard)
> - Missing fields (validated in autopilot)
> - Already-critical state (breakpoint returns "no threshold")
> - No recommended action (recovery returns NO_ACTION)
> - Single-row anomaly detection (DataFrame with 1 row)
> - Stable timeline (predictive returns STABLE)

---

### Bonus: Architecture & Trade-offs

**Q21. Why Streamlit over React/Vue for the dashboard?**
> Engineering prototype, not product. Streamlit: <200 lines for full UI, Python-native, live reload, session state built-in. React would add 10x code for same functionality. Can migrate later if needed.

**Q22. What would you change if this became a production product?**
> - Replace synthetic generator with AP controller adapters (Cisco DNA, Aruba Central, Mist)
> - Add authentication, RBAC, audit logging
> - Implement model registry & A/B testing for anomaly detector
> - Add real-time streaming (WebSocket) instead of slider-based scenarios
> - Containerize with health checks, Prometheus metrics
> - Integration test suite with hardware-in-loop

---

## D. 3–5 Minute Recruiter Demo Script

### Pre-Demo Setup (30 sec)
1. `streamlit run app/ui/dashboard.py`
2. Verify dashboard loads: executive summary, live state, chaos lab in sidebar

### Demo Flow

| Time | Action | Talking Point |
|------|--------|---------------|
| 0:00 | Show normal state | "Here's a healthy simulated network — 92 health score, 76 Mbps, 21 ms latency" |
| 0:30 | Inject **AP OVERLOAD** via Chaos Lab | "Now I inject an AP overload failure — 40 more clients, utilization jumps to 95%" |
| 1:00 | Click **🎬 FULL RECRUITER DEMO** | "One click runs the full detection → diagnosis → decision → validation workflow" |
| 1:30 | Show results | "Anomaly detected. Primary root cause: Channel Congestion (98/100). Evidence: 95% utilization, 68 clients, high retries" |
| 2:00 | Show remediation | "Cause-aware optimizer ranks actions: Change channel (relevance 92), Reduce clients (87), Reduce bandwidth (65)" |
| 2:30 | Show breakpoint | "Failure threshold: 87 additional clients before critical degradation" |
| 3:00 | Show recovery | "Simulated fix: Change channel → STRONG RECOVERY, health +24 points, throughput +18%" |
| 3:30 | Click **📝 Generate Engineering Explanation** | "Deterministic engines produced the numbers; AI layer writes the report" |
| 4:00 | Show disclaimer | "All simulated — real deployment needs hardware validation" |

### Key Differentiators to Highlight
- "Not just a dashboard — it's a **decision-support workflow**"
- "Deterministic engineering logic **separated from** AI explanations"
- "Cause-aware: **different root cause → different recommended action**"
- "Graceful degradation: **works without Ollama** in cloud"
- "Chaos Lab enables **repeatable failure testing**"

---

## E. Resume Description

**Project Title:** Wireless Autopilot — AI-Assisted Wireless Network Diagnostics & Decision-Support Platform

**Bullets:**
- Built a complete wireless engineering prototype combining deterministic analysis (health scoring, evidence-based root-cause, cause-aware optimization, what-if simulation, breakpoint search, recovery validation) with ML anomaly detection (Isolation Forest) and a controlled AI agent architecture.
- Designed a trust-boundary architecture where all numerical results originate from deterministic Python engines; local LLM (Qwen/Ollama) serves only as an explanation layer with automatic deterministic fallback for cloud deployment.
- Implemented Wireless Chaos Lab with 7 injectable failure scenarios (AP Overload, Weak Signal, Interference, etc.) feeding the same diagnostic pipeline for repeatable testing.
- Delivered a professional Streamlit dashboard exposing executive summary, live simulation, predictive degradation analysis, recruiter demo workflow, and AI-generated engineering reports.
- Deployed to Streamlit Community Cloud with zero-config graceful degradation when local Ollama is unavailable.

**Tech Stack:** Python, Pandas, NumPy, Scikit-learn (Isolation Forest), Streamlit, Ollama (local LLM), Git/GitHub

**Key Engineering Concepts Demonstrated:** Wireless telemetry analysis (RSSI, SNR, MCS, retry rate, channel utilization), anomaly detection, root-cause reasoning, cause-aware optimization, time-series trend analysis, failure threshold discovery, what-if simulation, recovery validation, AI agent tool-use architecture, deterministic/LLM trust boundaries.

---

*End of interview preparation package.*