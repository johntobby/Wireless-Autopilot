# 📡 Wireless Autopilot

**AI-assisted wireless systems diagnostics, optimization, predictive analysis, failure simulation, and recovery validation platform.**

Wireless Autopilot is a software-based engineering platform that analyzes wireless telemetry to detect network degradation, identify evidence-based root causes, evaluate remediation strategies through cause-aware optimization and what-if simulation, predict degradation trajectories, find simulated failure thresholds, and validate recovery.

> **Important:** This project currently uses simulated wireless telemetry and modeled outcomes. It is not a replacement for measurements from real wireless hardware, AP controllers, or RF test equipment.

---

## 🚀 What It Does

Wireless Autopilot combines deterministic wireless analysis, machine learning, optimization, simulation, predictive analysis, and a controlled AI explanation layer into one cohesive workflow:

```text
Wireless Telemetry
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

### 9. Predictive Wireless Analysis (`app/analysis/predictive.py` & `trend.py`)
Analyzes time-series degradation trajectories and computes prototype failure risk scores and horizon estimates.

### 10. Controlled AI Engineering Agent (`app/ai/agent.py` & `tools.py`)
Executes structured workflows (`inspect_network()`, `diagnose_network()`, `find_network_breakpoint()`, `simulate_recommended_fix()`) under strict architectural boundaries.

### 11. Dual AI Explanation Layer (`app/ai/engineer.py` & `deterministic_provider.py`)
Supports local Qwen/Ollama models with an automatic fallback to a deterministic explanation provider for hosted cloud environments (e.g., Streamlit Community Cloud).

---

## 🏗️ System Architecture

```text
                       ┌───────────────────────┐
                       │  Wireless Telemetry   │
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
│   ├── models/               # Isolation Forest anomaly model
│   ├── ui/                   # Streamlit dashboard (dashboard.py)
│   ├── autopilot.py          # Main orchestration pipeline
│   └── demo.py               # Recruiter demonstration workflow
├── data/
│   └── wifi_telemetry.csv    # Synthetic telemetry dataset
├── models/
│   └── isolation_forest.joblib  # Trained ML model
├── tests/                    # 13 test modules + test_all.py
├── docs/                     # Project audit, test reports, interview prep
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

---

## ⚠️ Engineering Limitations

* **Simulation Prototype:** All telemetry, predictions, optimization recommendations, failure thresholds, and recovery outcomes are generated by software models.
* **No Direct Hardware Control:** The system does not directly interface with physical access points, radio controllers, or real RF spectrum analyzers.
* **Production Requirements:** Real-world deployment requires integration with AP controller APIs (e.g., Cisco Catalyst/Meraki, Aruba), SNMP streaming telemetry, packet captures, and RF test chambers.

---

## 🎓 Author

**Tobby**  
Wireless Systems Engineering & AI/ML Development

---

## 📜 License

Educational and portfolio demonstration use.
