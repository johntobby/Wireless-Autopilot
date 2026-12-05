# Wireless Autopilot — Project Audit

**Date:** 2026-12-04  
**Branch:** main  
**Commit:** a4baafc (Add system architecture documentation)

---

## 1. Repository Structure

```
Wireless-Autopilot/
├── app/
│   ├── ai/                    # AI providers, agent, tools
│   │   ├── base.py           # AIProvider interface
│   │   ├── openai_provider.py
│   │   ├── ollama_provider.py
│   │   ├── engineer.py       # AIEngineer explanation layer
│   │   ├── agent.py          # WirelessAgent (controlled tools)
│   │   └── tools.py          # inspect/diagnose/breakpoint/simulate
│   ├── analysis/             # Deterministic engineering engines
│   │   ├── health.py         # Wireless health scoring
│   │   ├── root_cause.py     # Evidence-based diagnosis
│   │   ├── optimizer.py      # Cause-aware remediation + what-if
│   │   ├── confidence.py     # Deterministic confidence
│   │   ├── breakpoint.py     # Binary-search failure threshold
│   │   ├── recovery.py       # Recovery simulation
│   │   ├── trend.py          # Time-series trend analysis
│   │   ├── predictive.py     # Failure risk prediction
│   │   └── ai_engineer.py    # LLM prompt builder
│   ├── data/                 # Telemetry & simulation
│   │   ├── generator.py      # Synthetic telemetry
│   │   ├── timeline.py       # Degradation timeline
│   │   └── chaos.py          # Failure injection
│   ├── models/               # ML models
│   │   ├── anomaly.py        # Isolation Forest
│   │   └── train_anomaly.py  # Training script
│   ├── ui/                   # Streamlit dashboard
│   │   └── dashboard.py
│   ├── autopilot.py          # Main orchestration
│   └── demo.py               # Recruiter demo workflow
├── data/
│   └── wifi_telemetry.csv    # 1000-row synthetic dataset
├── models/
│   └── isolation_forest.joblib  # Trained model
├── tests/                    # 13 test modules + test_all.py
├── docs/
├── reports/                  # (empty)
├── .venv/                    # Local virtualenv (ignored)
├── .env                      # Contains OpenAI key (ignored, malformed)
├── .gitignore
├── requirements.txt
├── README.md                 # Has conversational leftovers
├── ARCHITECTURE.md           # Comprehensive architecture doc
└── run_tests.py              # Test runner (added)
```

---

## 2. Security Findings

| Severity | Finding | Location | Status |
|----------|---------|----------|--------|
| **CRITICAL** | `.env` contains apparent OpenAI API key (`sk-proj-...`) with malformed trailing command (`python -m tests.test_ai_engineer` glued to end). Key likely non-functional but must be rotated. | `.env` line 1 | ⚠️ In `.gitignore`, not tracked, but exposed locally |
| **INFO** | No other secrets found in tracked files | — | ✅ Clean |

---

## 3. Code Quality & Architecture Issues

### P0 — Critical (blocks startup/tests)

| # | Issue | File | Impact |
|---|-------|------|--------|
| 1 | **Empty `app/models/__init__.py`** — may cause import issues in some envs | `app/models/__init__.py` | Import failures possible |
| 2 | **Empty `app/models/predictor.py`** — module exists but empty | `app/models/predictor.py` | If imported, fails |
| 3 | **Empty `app/__init__.py`, `app/data/__init__.py`, `app/analysis/__init__.py`, `app/ui/__init__.py`** — technically fine for py≥3.3 but inconsistent | Various | Minor import risk |
| 4 | **README.md is raw AI output with conversational text** | `README.md` | Unprofessional for GitHub |
| 5 | **`tests/test_root_cause.py` has uncommitted rewrite** — user work to preserve | `tests/test_root_cause.py` | Must not overwrite |

### P1 — Important (logic inconsistencies)

| # | Issue | File | Impact |
|---|-------|------|--------|
| 6 | **Optimizer uses hardcoded relevance scores** — `channel_change=55`, `roam_stronger_ap=92`, etc. — does not adapt to specific root cause nuances. Explains why same scenario sometimes recommends "channel 21→149" vs "roam to stronger AP". | `app/analysis/optimizer.py:48-157` | Inconsistent recommendations |
| 7 | **`channel_change` action always targets channel 149** — hardcoded, doesn't consider current band/channel | `app/analysis/optimizer.py:54-56` | Unrealistic for 2.4 GHz |
| 8 | **What-if simulation uses fixed multipliers** — e.g., `channel_change` always +20% throughput, -12% latency — not context-aware | `app/analysis/optimizer.py:50-52` | Simulated estimates not tied to actual conditions |
| 9 | **No input validation in `run_autopilot`** — assumes row has all required fields | `app/autopilot.py` | Potential KeyError |
| 10 | **Confidence engine: `anomaly_support` binary (100/40)** — coarse | `app/analysis/confidence.py:30-32` | Could be more nuanced |
| 11 | **Breakpoint `is_critical` threshold includes `overall_score < 40`** but health statuses are HEALTHY≥80, DEGRADED≥60, CRITICAL<60 — the 40 threshold is arbitrary | `app/analysis/breakpoint.py:97-98` | Inconsistent boundary |
| 12 | **Recovery classification requires BOTH throughput AND latency improvement** for STRONG RECOVERY — strict | `app/analysis/recovery.py:162-166` | May under-report recovery |

### P2 — Polish (visual/deployment)

| # | Issue | File | Impact |
|---|-------|------|--------|
| 13 | Dashboard has no custom styling — default Streamlit look | `app/ui/dashboard.py` | Looks like student project |
| 14 | No `.streamlit/config.toml` for deployment config | — | Deployment friction |
| 15 | No `Dockerfile` / `.dockerignore` for containerization | — | Manual deploy only |
| 16 | No GitHub Actions CI workflow | — | No automated testing |
| 17 | Dashboard `run_demo` button hardcodes "AP OVERLOAD" — should be configurable | `app/ui/dashboard.py:382` | Limited demo flexibility |
| 18 | Ollama integration assumes local service — fails on Streamlit Cloud | `app/ai/ollama_provider.py` | Hosted demo needs fallback |
| 19 | `requirements.txt` includes heavy deps (torch not used, altair, plotly, pydeck unused in code) | `requirements.txt` | Bloated install |

---

## 4. Feature Verification Status

| Feature | Implemented | Tested | Verified | Notes |
|---------|-------------|--------|----------|-------|
| Wireless Health Engine | ✅ | ⬜ | ⬜ | `health.py` — deterministic, 4 dims + overall |
| ML Anomaly Detection (Isolation Forest) | ✅ | ⬜ | ⬜ | `anomaly.py` — trained model exists |
| Root-Cause Analysis | ✅ | ⬜ | ⬜ | `root_cause.py` — 4 categories, evidence-based |
| Cause-Aware Optimizer | ✅ | ⬜ | ⬜ | `optimizer.py` — but hardcoded relevance (Issue #6) |
| What-If Simulation | ✅ | ⬜ | ⬜ | `optimizer.py:simulate_action` — fixed multipliers (Issue #8) |
| Deterministic Confidence | ✅ | ⬜ | ⬜ | `confidence.py` — formula-based, no LLM |
| Predictive Analysis | ✅ | ⬜ | ⬜ | `predictive.py` + `trend.py` — prototype risk model |
| Chaos Lab | ✅ | ⬜ | ⬜ | `chaos.py` — 7 scenarios, injects into pipeline |
| Breakpoint Search | ✅ | ⬜ | ⬜ | `breakpoint.py` — binary search, returns metrics |
| Recovery Simulation | ✅ | ⬜ | ⬜ | `recovery.py` — before/after, 3-tier classification |
| AI Engineering Agent | ✅ | ⬜ | ⬜ | `agent.py` + `tools.py` — 4 tools, full mission |
| Local LLM (Ollama/Qwen) | ✅ | ⬜ | ⬜ | `ollama_provider.py` — needs graceful degradation |
| Streamlit Dashboard | ✅ | ⬜ | ⬜ | `dashboard.py` — functional, basic styling |
| Recruiter Demo | ✅ | ⬜ | ⬜ | `demo.py` + dashboard button — AP OVERLOAD only |

---

## 5. Test Suite Status

13 individual test modules + `test_all.py`. Need to execute to verify.

**Commands to run:**
```powershell
python -m tests.test_all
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
python -m tests.test_ai_engineer   # Requires Ollama
```

---

## 6. Deployment Readiness

| Check | Status | Notes |
|-------|--------|-------|
| Entry point (`app/ui/dashboard.py`) | ✅ | `streamlit run app/ui/dashboard.py` |
| `requirements.txt` | ⚠️ | Bloated; includes unused deps |
| Python version pin | ❌ | No `.python-version` or `pyproject.toml` |
| Streamlit config | ❌ | No `.streamlit/config.toml` |
| Local Ollama dependency | ⚠️ | `ollama_provider.py` — fails in cloud |
| Secrets management | ⚠️ | `.env` in `.gitignore`; OpenAI key malformed |
| Docker support | ❌ | No Dockerfile |
| CI/CD | ❌ | No GitHub Actions |

---

## 7. Immediate Action Plan

### Phase 1 (P0 - Critical, do now)
1. Fix empty `__init__.py` files (add minimal exports)
2. Remove or populate `app/models/predictor.py`
3. Clean up `README.md` (remove conversational text)
4. Preserve `tests/test_root_cause.py` uncommitted changes
5. Run full test suite to establish baseline

### Phase 2 (P1 - Important)
6. Fix optimizer hardcoded relevance scores (make cause-aware)
7. Make `channel_change` target channel band-appropriate
8. Add input validation to `run_autopilot`
9. Fix breakpoint critical threshold consistency
10. Relax recovery classification slightly
11. Add Ollama graceful fallback (deterministic explanation)

### Phase 3 (P2 - Polish)
12. Add custom CSS to dashboard
13. Create `.streamlit/config.toml`
14. Create `Dockerfile` + `.dockerignore`
15. Create GitHub Actions CI workflow
16. Clean `requirements.txt` (remove unused)
17. Add architecture diagram to README (Mermaid)
18. Prepare deployment docs

### Phase 4 (Documentation)
19. `docs/TEST_REPORT.md`
20. `docs/INTERVIEW_PREPARATION.md`
21. `docs/FINAL_RELEASE_REPORT.md`

---

## 8. Ledger / Decisions

| Decision | Rationale | Cost if Wrong |
|----------|-----------|---------------|
| Preserve uncommitted `test_root_cause.py` | User work; not our place to discard | Low — just a test variant |
| Fix optimizer relevance logic rather than force same output | Root cause: hardcoded scores don't adapt | Medium — could mask real issues |
| Add deterministic fallback for Ollama | Hosted demo can't reach local Ollama | Low — just more code paths |
| Don't add real hardware integration | Out of scope per instructions | N/A |

---

*End of audit. Proceeding to stabilization.*