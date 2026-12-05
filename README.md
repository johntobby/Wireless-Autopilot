# 📡 Wireless Autopilot

**AI-assisted wireless systems diagnostics, optimization, predictive analysis, failure simulation, and recovery validation platform.**

Wireless Autopilot is a software-based engineering platform that analyzes wireless telemetry to detect network degradation, identify evidence-based root causes, evaluate remediation strategies through cause-aware optimization and what-if simulation, predict degradation trajectories, find simulated failure thresholds, and validate recovery.

**v1.1.0 adds:** Live Windows Wi-Fi telemetry collection via Windows Native WLAN API, gateway/external ICMP probes, dual-mode dashboard (SIMULATION / LIVE), and JioFiber router integration framework.

> **Important:** Live Wi-Fi telemetry reads from the local Windows WLAN adapter. Router-side telemetry requires supported APIs. JioFiber stock firmware (SPEDJIO_JIDU6601_R3.2.6) exposes no machine-readable management APIs — router integration framework is complete but live data is unavailable without custom firmware (OpenWrt) or vendor API.

---

## 🚀 What It Does

Wireless Autopilot combines deterministic wireless analysis, machine learning, optimization, simulation, predictive analysis, and a controlled AI explanation layer into one cohesive workflow:

```text
Wireless Telemetry (Live or Simulated)
       ↓
Network Health Engine
       ↓
ML Anomaly Detection (Isolation Forest)
       ↓
Explainable Root-Cause Analysis
       ↓
Cause-Aware Remediation Optimizer
       ↓
What-If Simulation Model
       ↓
Failure Threshold Breakpoint Search
       ↓
Recovery Validation Simulation
       ↓
AI Engineering Explanation Layer
```

---

## 🧠 Core Features

### 1. Wireless Health Engine (`app/analysis/health.py`)
Evaluates signal quality, channel congestion, transmission reliability, and latency health into an overall score and status classification (`HEALTHY`, `DEGRADED`, `CRITICAL`).

### 2. ML Anomaly Detection (`app/models/anomaly.py`)
Uses an **Isolation Forest** model to analyze multi-dimensional wireless telemetry (`RSSI`, `SNR`, `Clients`, `Channel Utilization`, `Retry Rate`, `Packet Loss`, `Throughput`, `Latency`, `MCS`) and compute anomaly scores.

### 3. Explainable Root-Cause Analysis (`app/analysis/root_cause.py`)
Identifies probable root causes (Channel Congestion, Weak Signal / RF Quality, Transmission Reliability, Latency / Queueing) using interpretable weighted evidence.

### 4. Cause-Aware Remediation Optimizer (`app/analysis/optimizer.py`)
Ranks candidate remediation actions based on root-cause relevance and what-if simulation impact.

### 5. What-If Simulation (`app/analysis/optimizer.py`)
Simulates candidate actions and estimates changes in throughput, latency, quality, and health.

### 6. Failure Threshold Breakpoint Search (`app/analysis/breakpoint.py`)
Uses binary search to find the minimum simulated client load above current state that crosses critical degradation boundaries.

### 7. Recovery Simulation (`app/analysis/recovery.py`)
Simulates post-fix network states and classifies recovery as `STRONG RECOVERY`, `PARTIAL RECOVERY`, or `NO MEANINGFUL RECOVERY`.

### 8. Wireless Chaos Lab (`app/data/chaos.py`)
Injects controlled failure scenarios (`CHANNEL CONGESTION`, `WEAK SIGNAL`, `INTERFERENCE`, `AP OVERLOAD`, `ROAMING EVENT`, `MIXED FAILURE`) into telemetry streams.

### 7. Predictive Wireless Analysis (`app/analysis/predictive.py` & `trend.py`)
Analyzes time-series degradation trajectories and computes prototype failure risk scores and horizon estimates.

### 8. Controlled AI Engineering Agent (`app/ai/agent.py` & `tools.py`)
Executes structured workflows (`inspect_network()`, `diagnose_network()`, `find_network_breakpoint()`, `simulate_recommended_fix()`) under strict architectural boundaries.

### 8. Dual AI Explanation Layer (`app/ai/engineer.py` & `deterministic_provider.py`)
Supports local Qwen/Ollama models with an automatic fallback to a deterministic explanation provider for hosted cloud environments (e.g., Streamlit Community Cloud).

---

## 🏗️ System Architecture

```text
                       ┌───────────────────────┐
                       │  Wireless Telemetry   │
                       │  (Live Windows WLAN   │
                       │   or Simulated)       │
                       └───────────┬───────────┘
                                   │
                                   ▼
                       ┌───────────────────────┐
                       │   Health Engine       │
                       └───────────┬───────────┘
                                   │
                  ┌────────────────┴────────────────┐
                  │                                 │
                  ▼                                 ▼
        ┌───────────────────┐             ┌───────────────────┐
        │ Anomaly Detection │             │ Root-Cause Engine │
        │ (Isolation Forest)│             │ (Evidence-Based)  │
        └─────────┬─────────┘             └─────────┬─────────┘
                  │                                 │
                  └────────────────┬────────────────┘
                                   ▼
                       ┌───────────────────────┐
                       │ Cause-Aware Optimizer │
                       └───────────┬───────────┘
                                   │
            ┌──────────────────────┼──────────────────────┐
            ▼                      ▼                      ▼
     ┌──────────────┐       ┌──────────────┐       ┌──────────────┐
     │ Trend Engine │       │  Breakpoint  │       │  Recovery    │
     │ & Prediction │       │    Search    │       │  Simulation  │
     └──────┬───────┘       └──────┬───────┘       └──────┬───────┘
            │                      │                      │
            └──────────────────────┼──────────────────────┘
                                   ▼
                       ┌───────────────────────┐
                       │ Controlled AI Agent   │
                       └───────────┬───────────┘
                                   │
                                   ▼
                       ┌───────────────────────┐
                       │ AI Explanation Layer  │
                       │ (Ollama / Fallback)   │
                       └───────────┬───────────┘
                                   │
                                   ▼
                       ┌───────────────────────┐
                       │    Streamlit UI       │
                       └───────────────────────┘
```

---

## 📁 Project Structure

```text
Wireless-Autopilot/
├── app/
│   ├── ai/                    # AI providers, agent, tools, explanations
│   ├── analysis/             # Deterministic engineering engines
│   ├── data/                 # Telemetry generator, timeline, chaos lab
│   ├── integrations/         # Router integrations
│   │   └── routers/
│   │       ├── base.py       # Abstract router adapter
│   │       ├── discovery.py  # Router auto-discovery
│   │       ├── registry.py   # Adapter registry
│   │       └── jiofiber.py   # JioFiber JIDU6601 adapter
│   ├── models/               # Isolation Forest anomaly model
│   ├── telemetry/
│   │   ├── windows_wifi.py   # Windows WLAN API collector
│   │   ├── adapter.py        # Live → simulation adapter
│   │   └── models.py         # Telemetry data models
│   ├── ui/                   # Streamlit dashboard (dashboard.py)
│   ├── autopilot.py          # Main orchestration pipeline
│   └── demo.py               # Recruiter demonstration workflow
├── data/
│   └── wifi_telemetry.csv    # Synthetic telemetry dataset
├── models/
│   └── isolation_forest.joblib  # Trained ML model
├── tests/                    # 14 core tests + router integration tests
├── evidence/final-release/   # Screenshot evidence
├── docs/                     # Audit, test reports, release notes
├── .streamlit/               # Streamlit configuration
├── .gitignore
├── requirements.txt
├── ARCHITECTURE.md           # Detailed system architecture
└── README.md                 # This file
```

---

## 🛠️ Technology Stack

* **Language:** Python
* **Data Science:** Pandas, NumPy
* **Machine Learning:** Scikit-learn (Isolation Forest), Joblib
* **AI / NLP:** Ollama (local Qwen model) with deterministic fallback provider
* **Application Framework:** Streamlit
* **Windows API:** ctypes (WlanAPI)
* **Development & Version Control:** Git, GitHub

---

## ⚙️ Installation

```powershell
git clone https://github.com/johntobby/Wireless-Autopilot.git
cd Wireless-Autopilot

python -m venv .venv
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

---

## ▶️ Running the Dashboard

```powershell
streamlit run app/ui/dashboard.py
```

Open your browser at:
```text
http://localhost:8501
```

---

## 🎮 Operating Modes

### SIMULATION MODE (Default)
Uses generated telemetry from `data/wifi_telemetry.csv`. All diagnostic engines, chaos lab, breakpoint search, recovery simulation, and AI agent work with simulated data.

### LIVE WI-FI MONITORING
Collects real-time telemetry from the Windows Native WLAN API via ctypes:
- **SSID, BSSID, Channel, PHY type** (from WLAN_CONNECTION_ATTRIBUTES)
- **Signal Quality (0-100%)** and **RSSI (dBm)** (from association attributes)
- **RX/TX Link Rates** (Kbits/sec from association attributes)
- **Gateway/External ICMP probes** (latency, packet loss)

> **Note:** Live mode requires Windows with WLAN AutoConfig service running. RSSI and PHY accuracy depend on driver support.

---

## 🧪 Running Tests

```powershell
python -m tests.test_all
```

Individual component tests:
```powershell
python -m tests.test_health
python -m tests.test_anomaly
python -m tests.test_root_cause
python -m tests.test_optimizer
python -m tests.test_autopilot
python -m tests.test_timeline
python -m tests.test_predictive
python -m tests.test_chaos
python -m tests.test_breakpoint
python -m tests.test_recovery
python -m tests.test_agent
python -m tests.test_full_agent
python -m tests.test_recovery_mechanism
python -m tests.test_trend
python -m tests.test_router_integration
```

---

## 🧪 Live Hardware Verification

Collector output validated against `netsh wlan show interfaces`:

| Metric | Collector | netsh | Status |
|--------|-----------|-------|--------|
| SSID | Aditya@5G | Aditya@5G | ✅ |
| BSSID | FE:BF:77:54:A4:22 | fe:bf:77:54:a4:22 | ✅ |
| Channel | 11/157 | 11 | ✅ |
| RSSI | -58 dBm | N/A | ✅ Valid |
| Gateway Probe | ~3ms | N/A | ✅ |
| External Probe | ~49ms | N/A | ✅ |

---

## 🌐 JioFiber Router Integration

**Target:** JioFiber JIDU6601, Firmware SPEDJIO_JIDU6601_R3.2.6, Gateway 192.168.31.1

### Capability Assessment

| Capability | Status |
|------------|--------|
| Router identity / firmware | ❌ NOT EXPOSED BY STOCK FIRMWARE |
| Connected device list | ❌ NOT EXPOSED BY STOCK FIRMWARE |
| Client IP/MAC | ❌ NOT EXPOSED BY STOCK FIRMWARE |
| Wireless radio state | ❌ NOT EXPOSED BY STOCK FIRMWARE |
| Channel / width / utilization | ❌ NOT EXPOSED BY STOCK FIRMWARE |
| Retry / error counters | ❌ NOT EXPOSED BY STOCK FIRMWARE |
| Router uptime / stats | ❌ NOT EXPOSED BY STOCK FIRMWARE |

### Architecture Ready
- **Adapter:** `app/integrations/routers/jiofiber.py` (`JioFiberAdapter`)
- **Discovery:** Auto-detects JioFiber SPA (85% confidence)
- **Auth:** Form-based login with CSRF handling
- **Telemetry stubs:** HTML/JSON parsing for when APIs become available
- **Remediation:** 5 dry-run actions (channel, width, power, SSID, radio toggle)
- **Tests:** 16 passing unit tests with mocks

> **Limitation:** JioFiber stock firmware (SPEDJIO_JIDU6601_R3.2.6) exposes **no machine-readable management APIs** (REST, SNMP, UPnP, TR-069, mDNS). The framework is complete and ready for OpenWrt or vendor API integration.

---

## ☁️ Streamlit Community Cloud Deployment

**Public URL:** [pending deployment]

**Cloud Behavior:**
- ✅ Simulation mode works (no Windows WLAN API)
- ✅ Deterministic AI fallback (no Ollama required)
- ✅ Live Wi-Fi mode disabled/unavailable (no Windows WLAN API in cloud)
- ✅ Router monitoring shows "unavailable" (no local router access)
- ✅ No private telemetry or credentials exposed

---

## 🧪 Running Tests

```powershell
python -m tests.test_all
```

Individual component tests:
```powershell
python -m tests.test_health
python -m tests.test_anomaly
python -m tests.test_root_cause
python -m tests.test_optimizer
python -m tests.test_autopilot
python -m tests.test_timeline
python -m tests.test_predictive
python -m tests.test_chaos
python -m tests.test_breakpoint
python -m tests.test_recovery
python -m tests.test_agent
python -m tests.test_full_agent
python -m tests.test_recovery_mechanism
python -m tests.test_trend
python -m tests.test_router_integration
```

---

## 🎬 Recruiter Demo Workflow

1. Open the dashboard (`streamlit run app/ui/dashboard.py`).
2. Use the **Wireless Chaos Lab** in the sidebar to inject `AP OVERLOAD` or `MIXED FAILURE`.
3. Click **🎬 FULL RECRUITER DEMO** or **🧠 FULL AI ANALYSIS**.
4. Review the executive summary, primary root cause, telemetry evidence, cause-aware remediation, failure threshold breakpoint, and recovery simulation.
5. Click **📝 Generate Engineering Explanation** to see the structured AI engineering report.

---

## 🔐 Security

* Never commit `.env` or API credentials.
* `.gitignore` protects local credentials, virtual environments, and caches.
* Subprocess calls use list form (no shell injection).
* MAC/SSID/BSSID redacted in exports by default.
* No external telemetry transmission.
* Router credentials stored in session only, never logged.

---

## ⚠️ Engineering Limitations

* **Live telemetry limited to Windows WLAN API** — RSSI, PHY, link rates depend on driver support
* **Router-side telemetry requires supported APIs** — JioFiber stock firmware exposes none
* **Remediation is dry-run only on stock firmware** — requires OpenWrt or vendor API for execution
* **Simulation prototype** — models are software estimates, not RF measurements
* **No direct hardware control** — does not interface with physical APs or RF test equipment
* **Production requirements** — real deployment needs AP controller APIs (Cisco/Meraki, Aruba), SNMP, packet captures, RF test chambers

---

## 📊 Verified Release Metrics

| Component | Status |
|-----------|--------|
| Core Simulation | ✅ 14/14 tests pass |
| Windows Wi-Fi Telemetry | ✅ Hardware-verified vs netsh |
| Network Quality Probes | ✅ Gateway + External |
| Live Diagnostics | ✅ Pipeline functional |
| Dashboard | ✅ 11 sections operational |
| Router Framework | ✅ 16/16 tests pass |
| Security Audit | ✅ 8/8 checks pass |
| Screenshots | 15/16 captured |
| GitHub Release | ✅ Pushed to main |

---

## 🎓 Author

**Tobby**  
Wireless Systems Engineering & AI/ML Development

---

## 📜 License

Educational and portfolio demonstration use.