from __future__ import annotations

import sys
from pathlib import Path

# ============================================================
# PROJECT ROOT
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# IMPORTS
# ============================================================

import pandas as pd
import streamlit as st

from app.ai.agent import WirelessAgent
from app.ai.engineer import AIEngineer, PredictiveEngineer
from app.analysis.breakpoint import find_breakpoint
from app.analysis.predictive import analyze_trajectory
from app.analysis.recovery import simulate_recovery
from app.autopilot import run_autopilot
from app.data.chaos import apply_chaos_scenario
from app.data.timeline import build_timeline
from app.demo import run_demo
from app.integrations.routers import discover_router, JioFiberAdapter
from app.telemetry.adapter import create_live_adapter
from app.telemetry.models import CollectionStatus


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Wireless Autopilot",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# CUSTOM STYLING
# ============================================================

st.markdown("""
<style>
    /* Professional color scheme */
    :root {
        --primary: #1e3a5f;
        --secondary: #2d6a9e;
        --accent: #00b4d8;
        --success: #28a745;
        --warning: #ffc107;
        --danger: #dc3545;
        --light: #f8f9fa;
        --dark: #212529;
    }

    /* Header styling */
    .main-header {
        background: linear-gradient(90deg, var(--primary) 0%, var(--secondary) 100%);
        padding: 1.5rem;
        border-radius: 8px;
        margin-bottom: 2rem;
        color: white;
    }

    /* Metric cards */
    [data-testid="metric-container"] {
        background: white;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        padding: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }

    [data-testid="metric-container"]:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        border-color: var(--accent);
        transition: all 0.2s ease;
    }

    /* Status indicators */
    .status-healthy { color: var(--success); font-weight: 600; }
    .status-degraded { color: var(--warning); font-weight: 600; }
    .status-critical { color: var(--danger); font-weight: 600; }

    /* Section headers */
    h2 {
        color: var(--primary);
        border-bottom: 2px solid var(--accent);
        padding-bottom: 0.5rem;
        margin-top: 2rem;
    }

    h3 {
        color: var(--secondary);
        margin-top: 1.5rem;
    }

    /* Expander styling */
    .streamlit-expanderHeader {
        background: var(--light);
        border-radius: 4px;
        font-weight: 500;
    }

    /* Button styling */
    .stButton > button {
        border-radius: 6px;
        font-weight: 500;
        transition: all 0.2s ease;
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, var(--primary) 0%, var(--secondary) 100%);
        border: none;
    }

    .stButton > button[kind="primary"]:hover {
        box-shadow: 0 4px 12px rgba(30, 58, 95, 0.4);
    }

    /* Sidebar */
    .css-1d391kg {
        background: var(--light);
    }

    /* Alert/Info boxes */
    .stAlert {
        border-radius: 8px;
        border: none;
    }

    /* Caption styling */
    .stCaption {
        color: #6c757d;
        font-size: 0.85rem;
    }

    /* Divider */
    hr {
        border-color: #e0e0e0;
        margin: 2rem 0;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# SESSION STATE
# ============================================================

DEFAULT_STATE = {
    "chaos_active": False,
    "chaos_scenario": "NORMAL",
    "breakpoint_result": None,
    "autopilot_result": None,
    "recovery_result": None,
    "full_agent_result": None,
    "demo_result": None,
    "previous_scenario_index": None,
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ============================================================
# LOAD TELEMETRY
# ============================================================

try:
    telemetry_path = (
        PROJECT_ROOT
        / "data"
        / "wifi_telemetry.csv"
    )

    telemetry = pd.read_csv(telemetry_path)

except FileNotFoundError:
    st.error(
        "wifi_telemetry.csv was not found in data/."
    )
    st.stop()

except Exception as exc:
    st.error(
        f"Unable to load telemetry: {exc}"
    )
    st.stop()


if telemetry.empty:
    st.error("Telemetry dataset is empty.")
    st.stop()


# ============================================================
# LIVE WI-FI ADAPTER (initialized once)
# ============================================================

if "live_adapter" not in st.session_state:
    st.session_state.live_adapter = create_live_adapter()
    st.session_state.live_monitoring = False
    st.session_state.live_snapshot = None
    st.session_state.live_history = []

live_adapter = st.session_state.live_adapter

# ============================================================
# ROUTER ADAPTER (initialized once)
# ============================================================

if "router_adapter" not in st.session_state:
    st.session_state.router_adapter = None
    st.session_state.router_monitoring = False
    st.session_state.router_info = None
    st.session_state.router_devices = []
    st.session_state.router_radios = []
    st.session_state.router_last_test = None

# Auto-discover router
if st.session_state.router_adapter is None:
    try:
        discovered = discover_router()
        if discovered:
            st.session_state.router_adapter = discovered
    except Exception:
        pass


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("📡 Wireless Autopilot")
st.sidebar.caption("Engineering Control Panel")

# Operating mode selection - detect platform
import platform
is_windows = platform.system() == "Windows"

if is_windows:
    mode_options = ["SIMULATION", "LIVE WI-FI MONITORING"]
    mode_help = "SIMULATION uses generated telemetry. LIVE reads actual Windows Wi-Fi interface."
else:
    mode_options = ["SIMULATION"]
    mode_help = "LIVE Wi-Fi monitoring requires the local Windows application. Only SIMULATION mode is available on this platform."

mode = st.sidebar.radio(
    "Operating Mode",
    mode_options,
    index=0,
    help=mode_help
)

if mode == "SIMULATION":
    scenario_index = st.sidebar.slider(
        "Telemetry Scenario",
        min_value=0,
        max_value=len(telemetry) - 1,
        value=0,
    )

    selected_row = telemetry.iloc[scenario_index].copy()
else:
    # Live mode (only on Windows)
    selected_row = None
    if live_adapter:
        # Live monitoring controls
        st.sidebar.divider()
        st.sidebar.subheader("📶 Live Wi-Fi Monitoring")

        col1, col2 = st.sidebar.columns(2)
        with col1:
            if st.button("▶️ Start", disabled=st.session_state.live_monitoring, use_container_width=True):
                st.session_state.live_monitoring = True
                st.rerun()
        with col2:
            if st.button("⏹️ Stop", disabled=not st.session_state.live_monitoring, use_container_width=True):
                st.session_state.live_monitoring = False
                st.rerun()

        if st.sidebar.button("🔄 Refresh Now", use_container_width=True):
            if live_adapter:
                snapshot = live_adapter.collect_once(include_probes=True)
                st.session_state.live_snapshot = snapshot
                st.session_state.live_history.append(snapshot)
                # Keep last 100 snapshots
                if len(st.session_state.live_history) > 100:
                    st.session_state.live_history = st.session_state.live_history[-100:]
                st.rerun()

        # Sampling interval
        sampling_interval = st.sidebar.slider(
            "Sampling Interval (sec)",
            min_value=5,
            max_value=60,
            value=10,
            help="Interval between automatic live collections"
        )

        # Show last collection time
        if st.session_state.live_snapshot:
            st.sidebar.caption(f"Last update: {st.session_state.live_snapshot.timestamp.strftime('%H:%M:%S')}")

        # Auto-collect when monitoring
        if st.session_state.live_monitoring and live_adapter:
            import time
            last_collection = getattr(st.session_state, 'last_collection_time', 0)
            if time.time() - last_collection > sampling_interval:
                snapshot = live_adapter.collect_once(include_probes=True)
                st.session_state.live_snapshot = snapshot
                st.session_state.live_history.append(snapshot)
                if len(st.session_state.live_history) > 100:
                    st.session_state.live_history = st.session_state.live_history[-100:]
                st.session_state.last_collection_time = time.time()
                st.rerun()
    else:
        # Non-Windows platform - live monitoring not available
        st.sidebar.info("Live Wi-Fi monitoring requires the local Windows application.")

    # ============================================================
    # ROUTER MONITORING CONTROLS (JioFiber)
    # ============================================================

    router_adapter = st.session_state.router_adapter
    if router_adapter:
        st.sidebar.divider()
        st.sidebar.subheader("🌐 JioFiber Router Monitoring")

        # Authentication
        if not st.session_state.get("router_authenticated", False):
            st.sidebar.write("**Authentication Required**")
            router_user = st.sidebar.text_input("Username", value="admin", key="router_user")
            router_pass = st.sidebar.text_input("Password", type="password", key="router_pass")

            if st.sidebar.button("🔐 Authenticate", use_container_width=True):
                router_adapter.username = router_user
                router_adapter.password = router_pass
                if router_adapter.authenticate():
                    st.session_state.router_authenticated = True
                    st.sidebar.success("Authenticated!")
                    st.rerun()
                else:
                    st.sidebar.error("Authentication failed")
        else:
            col1, col2 = st.sidebar.columns(2)
            with col1:
                if st.button("🔄 Refresh", disabled=st.session_state.router_monitoring, use_container_width=True):
                    with st.spinner("Collecting router data..."):
                        st.session_state.router_info = router_adapter.get_router_info()
                        st.session_state.router_devices = router_adapter.get_connected_devices()
                        st.session_state.router_radios = router_adapter.get_radio_info()
                        st.session_state.router_last_test = __import__("datetime").datetime.now()
                    st.rerun()
            with col2:
                if st.button("🚪 Logout", use_container_width=True):
                    st.session_state.router_authenticated = False
                    st.session_state.router_info = None
                    st.session_state.router_devices = []
                    st.session_state.router_radios = []
                    st.rerun()

            # Auto-refresh
            router_interval = st.sidebar.slider(
                "Router Refresh (sec)",
                min_value=10,
                max_value=120,
                value=30,
                help="Interval between router data refreshes"
            )

            if st.session_state.router_last_test:
                st.sidebar.caption(f"Last update: {st.session_state.router_last_test.strftime('%H:%M:%S')}")

    # For live mode, use the latest snapshot or create a placeholder
    if st.session_state.live_snapshot:
        # Convert live snapshot to simulation-compatible row
        live_sim_row = live_adapter.to_simulation_row()
        if live_sim_row is not None:
            selected_row = live_sim_row
        else:
            selected_row = telemetry.iloc[0].copy()
    else:
        selected_row = telemetry.iloc[0].copy()


# ============================================================
# CLEAR RESULTS WHEN SCENARIO CHANGES
# ============================================================

previous_index = st.session_state.previous_scenario_index

if (
    previous_index is not None
    and previous_index != scenario_index
):
    st.session_state.autopilot_result = None
    st.session_state.breakpoint_result = None
    st.session_state.recovery_result = None
    st.session_state.full_agent_result = None
    st.session_state.demo_result = None

st.session_state.previous_scenario_index = scenario_index


# ============================================================
# CHAOS OPTIONS
# ============================================================

chaos_options = [
    "NORMAL",
    "CHANNEL CONGESTION",
    "WEAK SIGNAL",
    "INTERFERENCE",
    "AP OVERLOAD",
    "ROAMING EVENT",
    "MIXED FAILURE",
]

try:
    chaos_index = chaos_options.index(
        st.session_state.chaos_scenario
    )
except ValueError:
    chaos_index = 0


st.sidebar.divider()
st.sidebar.subheader("🔥 Wireless Chaos Lab")

chaos_scenario = st.sidebar.selectbox(
    "Failure Scenario",
    chaos_options,
    index=chaos_index,
)


# ============================================================
# CHAOS CONTROLS
# ============================================================

if st.sidebar.button(
    "🔥 INJECT FAILURE",
    width="stretch",
):
    st.session_state.chaos_scenario = chaos_scenario
    st.session_state.chaos_active = (
        chaos_scenario != "NORMAL"
    )

    st.session_state.autopilot_result = None
    st.session_state.breakpoint_result = None
    st.session_state.recovery_result = None
    st.session_state.full_agent_result = None
    st.session_state.demo_result = None

    st.rerun()


if st.sidebar.button(
    "↩ RESET NETWORK",
    width="stretch",
):
    st.session_state.chaos_scenario = "NORMAL"
    st.session_state.chaos_active = False

    st.session_state.autopilot_result = None
    st.session_state.breakpoint_result = None
    st.session_state.recovery_result = None
    st.session_state.full_agent_result = None
    st.session_state.demo_result = None

    st.rerun()


# ============================================================
# ACTIVE TELEMETRY
# ============================================================

if st.session_state.chaos_active:
    active_row = apply_chaos_scenario(
        selected_row,
        st.session_state.chaos_scenario,
    )
else:
    active_row = selected_row.copy()


# ============================================================
# SIDEBAR — AUTO BREAK
# ============================================================

st.sidebar.divider()
st.sidebar.subheader("🧨 Network Breakpoint")

if st.sidebar.button(
    "🔥 FIND NETWORK BREAKPOINT",
    width="stretch",
):
    with st.spinner(
        "Searching for network breakpoint..."
    ):
        try:
            breakpoint_result = find_breakpoint(
                active_row,
                minimum_clients=int(
                    active_row["clients"]
                ) + 1,
                maximum_clients=max(
                    int(active_row["clients"]) + 100,
                    int(active_row["clients"]) * 3,
                ),
            )

            st.session_state.breakpoint_result = (
                breakpoint_result
            )

        except Exception as exc:
            st.sidebar.error(
                f"Breakpoint search failed: {exc}"
            )


# ============================================================
# HEADER
# ============================================================

st.title("📡 Wireless Autopilot")

st.caption(
    "AI-assisted wireless diagnostics, optimization, "
    "predictive analysis, failure simulation, and recovery validation."
)


# ============================================================
# MODE BANNER
# ============================================================

if mode == "LIVE WI-FI MONITORING":
    st.info("📶 LIVE WI-FI MONITORING MODE — Reading actual Windows Wi-Fi interface")
elif st.session_state.chaos_active:
    st.error(
        f"🔥 ACTIVE FAILURE: "
        f"{st.session_state.chaos_scenario}"
    )
else:
    st.success("🟢 NORMAL SIMULATION")


# ============================================================
# LIVE WI-FI MONITORING SECTION
# ============================================================

if mode == "LIVE WI-FI MONITORING" and st.session_state.live_snapshot:
    snapshot = st.session_state.live_snapshot

    st.divider()
    st.header("📶 Live Wi-Fi Monitoring")

    # Connection status indicator
    status_col1, status_col2, status_col3, status_col4 = st.columns(4)

    with status_col1:
        if snapshot.connection_status == CollectionStatus.CONNECTED:
            st.success("🟢 CONNECTED")
        elif snapshot.connection_status == CollectionStatus.DISCONNECTED:
            st.error("🔴 DISCONNECTED")
        elif snapshot.connection_status == CollectionStatus.COLLECTION_ERROR:
            st.error("⚠️ COLLECTION ERROR")
        else:
            st.warning(f"⚪ {snapshot.connection_status.value}")

    with status_col2:
        if snapshot.ssid.is_available():
            st.metric("SSID", snapshot.ssid.value)
        else:
            st.metric("SSID", "UNAVAILABLE")

    with status_col3:
        if snapshot.signal_quality_pct.is_available():
            st.metric("Signal Quality", f"{snapshot.signal_quality_pct.value}%")
        else:
            st.metric("Signal Quality", "UNAVAILABLE")

    with status_col4:
        if snapshot.rssi_dbm.is_available():
            st.metric("RSSI", f"{snapshot.rssi_dbm.value} dBm")
        else:
            st.metric("RSSI", "UNAVAILABLE")

    # Detailed metrics
    detail_col1, detail_col2 = st.columns(2)

    with detail_col1:
        st.subheader("Connection Details")
        if snapshot.interface_name:
            st.write(f"**Interface:** {snapshot.interface_name}")
        if snapshot.channel.is_available():
            st.write(f"**Channel:** {snapshot.channel.value}")
        if snapshot.phy_type.is_available():
            st.write(f"**PHY Type:** {snapshot.phy_type.value}")

    with detail_col2:
        st.subheader("Link Rates & Signal")
        if snapshot.rx_link_rate_mbps.is_available():
            st.write(f"**RX Rate:** {snapshot.rx_link_rate_mbps.value} Mbps")
        if snapshot.tx_link_rate_mbps.is_available():
            st.write(f"**TX Rate:** {snapshot.tx_link_rate_mbps.value} Mbps")
        if snapshot.rssi_dbm.is_available():
            st.write(f"**RSSI:** {snapshot.rssi_dbm.value} dBm")
        if snapshot.signal_quality_pct.is_available():
            st.write(f"**Signal Quality:** {snapshot.signal_quality_pct.value}%")

    # Network Quality Probes
    st.subheader("Network Quality Probes")

    probe_col1, probe_col2 = st.columns(2)

    with probe_col1:
        st.write("**Gateway Probe**")
        if snapshot.gateway_ip.is_available():
            st.write(f"Gateway IP: {snapshot.gateway_ip.value}")
        if snapshot.gateway_probe:
            probe = snapshot.gateway_probe
            if probe.success:
                st.success(f"Avg Latency: {probe.avg_latency_ms} ms")
                st.write(f"Min: {probe.min_latency_ms} ms | Max: {probe.max_latency_ms} ms")
                st.write(f"Packet Loss: {probe.packet_loss_pct:.1f}%")
                st.write(f"Packets: {probe.packets_received}/{probe.packets_sent}")
            else:
                st.error(f"Probe failed: {probe.error or 'Unknown error'}")
        else:
            st.write("No gateway probe data")

    with probe_col2:
        st.write("**External Probe (8.8.8.8)**")
        if snapshot.external_probe:
            probe = snapshot.external_probe
            if probe.success:
                st.success(f"Avg Latency: {probe.avg_latency_ms} ms")
                st.write(f"Min: {probe.min_latency_ms} ms | Max: {probe.max_latency_ms} ms")
                st.write(f"Packet Loss: {probe.packet_loss_pct:.1f}%")
                st.write(f"Packets: {probe.packets_received}/{probe.packets_sent}")
            else:
                st.error(f"Probe failed: {probe.error or 'Unknown error'}")
        else:
            st.write("No external probe data")

    # Live history chart
    if len(st.session_state.live_history) > 1:
        st.subheader("Signal History")
        import pandas as pd
        history_data = []
        for snap in st.session_state.live_history:
            history_data.append({
                "Time": snap.timestamp,
                "RSSI (dBm)": snap.rssi_dbm.value if snap.rssi_dbm.is_available() else None,
                "Signal Quality (%)": snap.signal_quality_pct.value if snap.signal_quality_pct.is_available() else None,
                "Gateway Latency (ms)": snap.gateway_probe.avg_latency_ms if snap.gateway_probe and snap.gateway_probe.success else None,
            })
        if history_data:
            df = pd.DataFrame(history_data)
            st.line_chart(df.set_index("Time"))

    # Warnings
    if snapshot.warnings:
        st.subheader("⚠️ Warnings")
        for warning in snapshot.warnings:
            st.warning(warning)

    st.caption(f"Last update: {snapshot.timestamp.strftime('%H:%M:%S')} | Duration: {snapshot.collection_duration_ms:.0f}ms")


# ============================================================
# JIOFIBER ROUTER MONITORING
# ============================================================

router_adapter = st.session_state.router_adapter
if router_adapter and st.session_state.get("router_authenticated", False):
    st.divider()
    st.header("🌐 JioFiber Router Monitoring (JIDU6601)")

    # Router Identity
    if st.session_state.router_info:
        info = st.session_state.router_info

        r1, r2, r3, r4 = st.columns(4)

        with r1:
            st.metric("Manufacturer", info.manufacturer or "Unknown")
        with r2:
            st.metric("Model", info.model or "Unknown")
        with r3:
            st.metric("Firmware", info.firmware_version or "Unknown")
        with r4:
            if info.uptime_seconds > 0:
                days = info.uptime_seconds // 86400
                hours = (info.uptime_seconds % 86400) // 3600
                st.metric("Uptime", f"{days}d {hours}h")
            else:
                st.metric("Uptime", "Unknown")

        if info.mac_address:
            st.write(f"**MAC Address:** {info.mac_address}")
        if info.raw_data:
            with st.expander("Raw Router Data"):
                st.json(info.raw_data)

    # Connected Devices
    if st.session_state.router_devices:
        st.subheader("📱 Connected Devices")

        device_data = []
        for device in st.session_state.router_devices:
            safe = device.to_safe_dict(redact_mac=True)
            device_data.append(safe)

        if device_data:
            import pandas as pd
            df = pd.DataFrame(device_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.caption(f"Total: {len(device_data)} devices | MAC addresses redacted for privacy")
    else:
        st.info("No connected device data available. Click 'Refresh' in sidebar.")

    # Radio Information
    if st.session_state.router_radios:
        st.subheader("📶 Radio Status")

        for radio in st.session_state.router_radios:
            with st.expander(f"{radio.band} - Channel {radio.channel} ({'Enabled' if radio.enabled else 'Disabled'})", expanded=True):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write(f"**SSID:** {radio.ssid or 'Unknown'}")
                    st.write(f"**BSSID:** {radio.bssid or 'Unknown'}")
                    st.write(f"**Encryption:** {radio.encryption or 'Unknown'}")
                    st.write(f"**Channel Width:** {radio.channel_width or 'Unknown'}")
                    st.write(f"**TX Power:** {radio.tx_power} dBm")

                with col2:
                    st.write(f"**Connected Clients:** {radio.connected_clients}")
                    st.write(f"**Channel Utilization:** {radio.channel_utilization:.1f}%")
                    st.write(f"**RX Bytes:** {radio.rx_bytes:,}")
                    st.write(f"**TX Bytes:** {radio.tx_bytes:,}")

                with col3:
                    st.write(f"**RX Errors:** {radio.rx_errors}")
                    st.write(f"**TX Errors:** {radio.tx_errors}")
                    if radio.raw_data:
                        st.write(f"**Data Source:** {radio.data_source.value}")

    if st.session_state.router_last_test:
        st.caption(f"Router data last updated: {st.session_state.router_last_test.strftime('%H:%M:%S')}")


# ============================================================
# EXECUTIVE SUMMARY
# ============================================================

st.subheader("📊 Executive Network Summary")

e1, e2, e3, e4 = st.columns(4)

mode_display = mode
if mode == "SIMULATION":
    mode_display = "FAILURE" if st.session_state.chaos_active else "NORMAL"

e1.metric(
    "Network Mode",
    mode_display,
)

e2.metric(
    "Clients",
    int(active_row.get("clients", 1)) if not pd.isna(active_row.get("clients", 1)) else 1,
)

e3.metric(
    "Throughput",
    f"{active_row.get('throughput_mbps', 0):.1f} Mbps" if not pd.isna(active_row.get("throughput_mbps", 0)) else "N/A",
)

e4.metric(
    "Utilization",
    f"{active_row.get('channel_utilization_pct', 0):.1f}%" if not pd.isna(active_row.get("channel_utilization_pct", 0)) else "N/A",
)


# ============================================================
# LIVE SIMULATION STATE (for simulation mode)
# ============================================================

if mode == "SIMULATION":
    st.subheader("📡 Live Simulation State")

    s1, s2 = st.columns(2)

    with s1:
        st.write(
            f"**Band:** {active_row['band']}"
        )
        st.write(
            f"**Channel:** {int(active_row['channel'])}"
        )
        st.write(
            f"**Bandwidth:** "
            f"{int(active_row['bandwidth_mhz'])} MHz"
        )
        st.write(
            f"**Clients:** "
            f"{int(active_row['clients'])}"
        )

    with s2:
        st.write(
            f"**RSSI:** "
            f"{active_row['rssi_dbm']:.2f} dBm"
        )
        st.write(
            f"**SNR:** "
            f"{active_row['snr_db']:.2f} dB"
        )
        st.write(
            f"**Retry Rate:** "
            f"{active_row['retry_rate_pct']:.2f}%"
        )
        st.write(
            f"**Packet Loss:** "
            f"{active_row['packet_loss_pct']:.2f}%"
        )


# ============================================================
# DEMO ACTIONS
# ============================================================

st.header("🚀 Engineering Actions")

demo_col, ai_col, auto_col = st.columns(3)


# ============================================================
# FULL RECRUITER DEMO
# ============================================================

with demo_col:

    if st.button(
        "🎬 FULL RECRUITER DEMO",
        type="primary",
        width="stretch",
    ):
        with st.spinner(
            "Running complete recruiter demonstration..."
        ):
            try:
                demo_result = run_demo(
                    telemetry,
                    scenario_index=scenario_index,
                    failure="AP OVERLOAD",
                )

                st.session_state.demo_result = (
                    demo_result
                )

                st.session_state.autopilot_result = (
                    demo_result["analysis"]["diagnosis"]
                )

                st.session_state.full_agent_result = (
                    demo_result["analysis"]
                )

                st.session_state.recovery_result = None

            except Exception as exc:
                st.error(
                    f"Demo failed: {exc}"
                )


# ============================================================
# FULL AI ENGINEERING ANALYSIS
# ============================================================

with ai_col:

    if st.button(
        "🧠 FULL AI ANALYSIS",
        width="stretch",
    ):
        with st.spinner(
            "AI Engineer is analyzing the network..."
        ):
            try:
                agent = WirelessAgent(
                    active_row
                )

                full_analysis = (
                    agent.full_analysis()
                )

                st.session_state.full_agent_result = (
                    full_analysis
                )

                st.session_state.autopilot_result = (
                    full_analysis["diagnosis"]
                )

                st.session_state.recovery_result = None

            except Exception as exc:
                st.error(
                    f"AI analysis failed: {exc}"
                )


# ============================================================
# STANDARD AUTOPILOT
# ============================================================

with auto_col:

    if st.button(
        "🚀 RUN AUTOPILOT",
        width="stretch",
    ):
        with st.spinner(
            "Running wireless diagnostics..."
        ):
            try:
                result = run_autopilot(
                    active_row
                )

                st.session_state.autopilot_result = (
                    result
                )

                st.session_state.recovery_result = None

            except Exception as exc:
                st.error(
                    f"Autopilot failed: {exc}"
                )


# ============================================================
# STORED RESULTS
# ============================================================

result = st.session_state.autopilot_result
demo_result = st.session_state.demo_result
full_agent_result = st.session_state.full_agent_result


# ============================================================
# FULL DEMO RESULT
# ============================================================

if demo_result is not None:

    demo_analysis = demo_result["analysis"]
    demo_summary = demo_analysis[
        "engineering_summary"
    ]

    st.divider()
    st.header("🎬 Recruiter Demo Result")

    d1, d2, d3, d4 = st.columns(4)

    d1.metric(
        "Status",
        demo_summary["network_status"],
    )

    d2.metric(
        "Health",
        f"{demo_summary['health_score']:.1f}/100",
    )

    d3.metric(
        "Confidence",
        f"{demo_summary['diagnostic_confidence']:.1f}/100",
    )

    threshold = demo_summary[
        "failure_threshold_clients"
    ]

    d4.metric(
        "Failure Threshold",
        (
            str(threshold)
            if threshold is not None
            else "N/A"
        ),
    )

    st.subheader("Engineering Decision")

    st.error(
        f"Primary cause: "
        f"{demo_summary['primary_root_cause']}"
    )

    st.success(
        f"🎯 Recommended action: "
        f"{demo_summary['recommended_action']}"
    )

    st.write(
        f"Simulated improvement: "
        f"**{demo_summary['simulated_improvement']:.2f}%**"
    )

    st.write(
        f"Recovery result: "
        f"**{demo_summary['recovery_status']}**"
    )

    st.caption(
        "Demo values are generated from simulated telemetry "
        "and software-model outcomes."
    )


# ============================================================
# FULL AI ENGINEERING RESULT
# ============================================================

if full_agent_result is not None:

    summary = full_agent_result[
        "engineering_summary"
    ]

    st.divider()
    st.header("🧠 AI Engineering Mission")

    a1, a2, a3, a4 = st.columns(4)

    a1.metric(
        "Status",
        summary["network_status"],
    )

    a2.metric(
        "Health",
        f"{summary['health_score']:.1f}/100",
    )

    a3.metric(
        "Confidence",
        f"{summary['diagnostic_confidence']:.1f}/100",
    )

    threshold = summary[
        "failure_threshold_clients"
    ]

    a4.metric(
        "Breakpoint",
        (
            str(threshold)
            if threshold is not None
            else "N/A"
        ),
    )

    st.subheader("🔍 Primary Root Cause")

    st.error(
        f"{summary['primary_root_cause']} "
        f"— {summary['primary_cause_score']:.1f}/100"
    )

    st.subheader("🎯 Recommended Action")

    st.success(
        f"**{summary['recommended_action']}**"
    )

    st.write(
        f"Simulated improvement: "
        f"**{summary['simulated_improvement']:.2f}%**"
    )

    st.subheader("🔄 Recovery")

    recovery_status = summary[
        "recovery_status"
    ]

    if recovery_status == "STRONG RECOVERY":
        st.success(
            f"✅ {recovery_status}"
        )
    elif recovery_status == "PARTIAL RECOVERY":
        st.warning(
            f"🟡 {recovery_status}"
        )
    else:
        st.error(
            f"🔴 {recovery_status}"
        )

    st.info(
        "Deterministic wireless engines provide the numerical "
        "results; the AI layer is used for engineering synthesis "
        "and explanation."
    )

    # Add AI Engineer explanation
    if st.button("📝 Generate Engineering Explanation", key="gen_explanation_full"):
        with st.spinner("Generating engineering explanation..."):
            try:
                engineer = AIEngineer()
                explanation = engineer.diagnose(full_agent_result["diagnosis"])
                st.session_state["full_explanation"] = explanation
            except Exception as exc:
                st.error(f"Explanation failed: {exc}")

    if "full_explanation" in st.session_state:
        st.divider()
        st.subheader("📋 Engineering Explanation")
        st.markdown(st.session_state["full_explanation"])


# ============================================================
# STANDARD AUTOPILOT RESULT
# ============================================================

if result is not None:

    health = result["health"]

    st.divider()
    st.header("🤖 Autopilot Diagnosis")

    # --------------------------------------------------------
    # HEALTH SUMMARY
    # --------------------------------------------------------

    st.subheader("Network Health")

    h1, h2, h3, h4 = st.columns(4)

    h1.metric(
        "Overall",
        f"{health['overall_score']:.2f}/100",
    )

    h2.metric(
        "Signal",
        f"{health['signal_score']:.2f}",
    )

    h3.metric(
        "Congestion",
        f"{health['congestion_score']:.2f}",
    )

    h4.metric(
        "Reliability",
        f"{health['reliability_score']:.2f}",
    )

    if health["status"] == "HEALTHY":
        st.success(
            f"Network Status: {health['status']}"
        )
    elif health["status"] == "DEGRADED":
        st.warning(
            f"Network Status: {health['status']}"
        )
    else:
        st.error(
            f"Network Status: {health['status']}"
        )

    # --------------------------------------------------------
    # ANOMALY
    # --------------------------------------------------------

    st.subheader("Anomaly Detection")

    anomaly = result["anomaly"]

    an1, an2 = st.columns(2)

    an1.metric(
        "Anomaly",
        "YES"
        if anomaly["is_anomaly"]
        else "NO",
    )

    an2.metric(
        "Anomaly Score",
        f"{anomaly['anomaly_score']:.6f}",
    )

    # --------------------------------------------------------
    # ROOT CAUSE
    # --------------------------------------------------------

    st.subheader("Root-Cause Analysis")

    for index, cause in enumerate(
        result["root_causes"],
        start=1,
    ):

        with st.expander(
            (
                f"{index}. {cause['name']} — "
                f"{cause['score']:.2f}/100"
            ),
            expanded=(index == 1),
        ):

            for evidence in cause["evidence"]:
                st.write(
                    f"• {evidence}"
                )

    # --------------------------------------------------------
    # REMEDIATION OPTIONS
    # --------------------------------------------------------

    st.subheader(
        "Cause-Aware Remediation"
    )

    for index, action in enumerate(
        result["candidate_actions"],
        start=1,
    ):

        with st.expander(
            f"{index}. {action['action']}"
        ):

            r1, r2, r3 = st.columns(3)

            r1.metric(
                "Relevance",
                f"{action['relevance_score']:.1f}/100",
            )

            r2.metric(
                "Improvement",
                f"{action['improvement']:.1f}%",
            )

            r3.metric(
                "Predicted Quality",
                f"{action['predicted_quality']:.1f}",
            )

            st.write(
                f"**Throughput:** "
                f"{action['predicted_throughput']:.2f} Mbps"
            )

            st.write(
                f"**Latency:** "
                f"{action['predicted_latency']:.2f} ms"
            )

            st.write(
                f"**Reason:** "
                f"{action['rationale']}"
            )

    # --------------------------------------------------------
    # RECOMMENDED ACTION
    # --------------------------------------------------------

    st.subheader(
        "🎯 Recommended Remediation"
    )

    recommended = result[
        "recommended_action"
    ]

    if recommended:

        st.success(
            f"🎯 **{recommended['action']}**"
        )

        st.caption(
            "Selected by cause-aware ranking and software "
            "what-if simulation."
        )

        rr1, rr2, rr3 = st.columns(3)

        rr1.metric(
            "Predicted Throughput",
            f"{recommended['predicted_throughput']:.2f} Mbps",
        )

        rr2.metric(
            "Predicted Latency",
            f"{recommended['predicted_latency']:.2f} ms",
        )

        rr3.metric(
            "Predicted Quality",
            f"{recommended['predicted_quality']:.2f}",
        )

        st.write(
            f"Estimated improvement: "
            f"**{recommended['improvement']:.2f}%**"
        )

        st.info(
            recommended["rationale"]
        )

        # ----------------------------------------------------
        # RECOVERY BUTTON
        # ----------------------------------------------------

        if st.button(
            "🔄 SIMULATE RECOMMENDED FIX",
            width="stretch",
        ):

            with st.spinner(
                "Simulating recovery..."
            ):
                try:

                    recovery = simulate_recovery(
                        active_row,
                        recommended,
                    )

                    st.session_state.recovery_result = (
                        recovery
                    )

                except Exception as exc:

                    st.error(
                        f"Recovery simulation failed: {exc}"
                    )

    else:
        st.warning(
            "No remediation action was available."
        )

    # --------------------------------------------------------
    # CONFIDENCE
    # --------------------------------------------------------

    st.metric(
        "Diagnostic Confidence",
        f"{result['confidence']:.2f}/100",
    )

    st.caption(
        "Confidence is calculated by the deterministic "
        "Wireless Autopilot engine."
    )

    # AI Engineer explanation for standard autopilot
    if st.button("📝 Generate Engineering Explanation", key="gen_explanation_std"):
        with st.spinner("Generating engineering explanation..."):
            try:
                engineer = AIEngineer()
                explanation = engineer.diagnose(result)
                st.session_state["std_explanation"] = explanation
            except Exception as exc:
                st.error(f"Explanation failed: {exc}")

    if "std_explanation" in st.session_state:
        st.divider()
        st.subheader("📋 Engineering Explanation")
        st.markdown(st.session_state["std_explanation"])


# ============================================================
# RECOVERY VALIDATION
# ============================================================

recovery_result = st.session_state.recovery_result

if recovery_result is not None:

    st.divider()
    st.header("🔄 Recovery Validation")

    if recovery_result.recovery_status == "STRONG RECOVERY":
        st.success(
            f"✅ {recovery_result.recovery_status}"
        )
    elif recovery_result.recovery_status == "PARTIAL RECOVERY":
        st.warning(
            f"🟡 {recovery_result.recovery_status}"
        )
    else:
        st.error(
            f"🔴 {recovery_result.recovery_status}"
        )

    before, after = st.columns(2)

    with before:

        st.subheader("Before Fix")

        st.metric(
            "Health",
            f"{recovery_result.before_health:.2f}/100",
        )

        st.metric(
            "Throughput",
            f"{recovery_result.before_throughput:.2f} Mbps",
        )

        st.metric(
            "Latency",
            f"{recovery_result.before_latency:.2f} ms",
        )

        st.metric(
            "Quality",
            f"{recovery_result.before_quality:.2f}",
        )

    with after:

        st.subheader("After Simulated Fix")

        st.metric(
            "Health",
            f"{recovery_result.after_health:.2f}/100",
            delta=f"+{recovery_result.health_improvement:.2f}",
        )

        st.metric(
            "Throughput",
            f"{recovery_result.after_throughput:.2f} Mbps",
            delta=(
                f"+{recovery_result.throughput_recovery_pct:.2f}%"
            ),
        )

        st.metric(
            "Latency",
            f"{recovery_result.after_latency:.2f} ms",
            delta=(
                f"{recovery_result.latency_improvement_pct:.2f}%"
            ),
        )

        st.metric(
            "Quality",
            f"{recovery_result.after_quality:.2f}",
            delta=(
                f"+{recovery_result.quality_improvement:.2f}"
            ),
        )

    st.info(
        recovery_result.explanation
    )

    st.caption(
        "⚠ Predicted recovery values are software-model "
        "estimates and are not physical RF measurements."
    )


# ============================================================
# PREDICTIVE ANALYSIS
# ============================================================

st.divider()
st.header("🔮 Predictive Wireless Analysis")

try:

    if st.session_state.chaos_active:
        timeline_source = pd.DataFrame(
            [active_row]
        )
    else:
        timeline_source = telemetry

    timeline = build_timeline(
        timeline_source
    )

    predictive_result = analyze_trajectory(
        timeline
    )

except Exception as exc:

    st.error(
        f"Predictive analysis failed: {exc}"
    )
    st.stop()


# ============================================================
# PREDICTIVE CHART
# ============================================================

st.subheader(
    "Network Degradation Trajectory"
)

chart_data = timeline[
    [
        "channel_utilization_pct",
        "retry_rate_pct",
        "throughput_mbps",
        "latency_ms",
    ]
].copy()

st.line_chart(
    chart_data,
    width="stretch",
)


# ============================================================
# PREDICTIVE SUMMARY
# ============================================================

prediction = predictive_result[
    "failure_prediction"
]

p1, p2, p3 = st.columns(3)

p1.metric(
    "Failure Risk",
    f"{prediction['risk_score']:.0f}/100",
)

p2.metric(
    "Status",
    prediction["status"],
)

p3.metric(
    "Horizon",
    (
        f"{prediction['horizon_steps']} observations"
        if prediction["horizon_steps"] is not None
        else "N/A"
    ),
)


if prediction["status"] == "STABLE":

    st.success(
        "🟢 The simulated network is currently stable."
    )

elif prediction["status"] == "DEGRADING":

    st.warning(
        "🟡 The simulated network is showing degradation."
    )

elif prediction["status"] == "HIGH RISK":

    st.warning(
        "🟠 Network performance is trending toward failure."
    )

else:

    st.error(
        "🔴 Failure risk is high in the simulation."
    )


# Predictive AI explanation
if st.button("📝 Generate Predictive Explanation", key="gen_explanation_pred"):
    with st.spinner("Generating predictive explanation..."):
        try:
            pred_engineer = PredictiveEngineer()
            pred_explanation = pred_engineer.explain(predictive_result)
            st.session_state["pred_explanation"] = pred_explanation
        except Exception as exc:
            st.error(f"Predictive explanation failed: {exc}")

if "pred_explanation" in st.session_state:
    st.divider()
    st.subheader("📋 Predictive Analysis Explanation")
    st.markdown(st.session_state["pred_explanation"])


# ============================================================
# TREND DETAILS
# ============================================================

st.subheader(
    "Trend Analysis"
)

for metric, values in predictive_result[
    "trends"
].items():

    direction = values["direction"]

    if direction == "INCREASING":
        icon = "📈"
    elif direction == "DECREASING":
        icon = "📉"
    else:
        icon = "➡️"

    st.write(
        f"{icon} **{metric}** — "
        f"{values['start']:.2f} → "
        f"{values['end']:.2f} "
        f"({direction})"
    )


# ============================================================
# DEGRADATION SIGNALS
# ============================================================

st.subheader(
    "⚠️ Degradation Signals"
)

if prediction["reasons"]:

    for reason in prediction["reasons"]:
        st.write(
            f"• {reason}"
        )

else:

    st.write(
        "No significant degradation signals detected."
    )


# ============================================================
# CHAOS COMPARISON
# ============================================================

if st.session_state.chaos_active:

    st.divider()
    st.header("🔥 Active Failure Simulation")

    st.write(
        f"**Scenario:** "
        f"{st.session_state.chaos_scenario}"
    )

    before_col, after_col = st.columns(2)

    with before_col:

        st.subheader("Before Failure")

        st.write(
            f"Throughput: "
            f"{selected_row['throughput_mbps']:.2f} Mbps"
        )

        st.write(
            f"Latency: "
            f"{selected_row['latency_ms']:.2f} ms"
        )

        st.write(
            f"Clients: "
            f"{int(selected_row['clients'])}"
        )

        st.write(
            f"Utilization: "
            f"{selected_row['channel_utilization_pct']:.2f}%"
        )

    with after_col:

        st.subheader("After Failure")

        st.write(
            f"Throughput: "
            f"{active_row['throughput_mbps']:.2f} Mbps"
        )

        st.write(
            f"Latency: "
            f"{active_row['latency_ms']:.2f} ms"
        )

        st.write(
            f"Clients: "
            f"{int(active_row['clients'])}"
        )

        st.write(
            f"Utilization: "
            f"{active_row['channel_utilization_pct']:.2f}%"
        )


# ============================================================
# AUTO BREAK RESULTS
# ============================================================

breakpoint_result = st.session_state.breakpoint_result

if breakpoint_result is not None:

    st.divider()
    st.header("🧨 Network Breakpoint")

    st.warning(
        "Minimum simulated client load above the current "
        "state that crosses the configured critical boundary."
    )

    b1, b2, b3, b4 = st.columns(4)

    b1.metric(
        "Current Clients",
        f"{breakpoint_result.current_clients}",
    )

    b2.metric(
        "Failure Threshold",
        f"{breakpoint_result.threshold_clients}",
    )

    b3.metric(
        "Health at Threshold",
        f"{breakpoint_result.health_score:.1f}/100",
    )

    b4.metric(
        "Iterations",
        f"{breakpoint_result.iterations}",
    )

    additional_clients = (
        breakpoint_result.threshold_clients
        - breakpoint_result.current_clients
    )

    st.write(
        f"**Additional clients required:** "
        f"{additional_clients}"
    )

    st.subheader(
        "Threshold Conditions"
    )

    t1, t2, t3, t4 = st.columns(4)

    t1.metric(
        "Utilization",
        f"{breakpoint_result.utilization_pct:.2f}%",
    )

    t2.metric(
        "Retry Rate",
        f"{breakpoint_result.retry_rate_pct:.2f}%",
    )

    t3.metric(
        "Throughput",
        f"{breakpoint_result.throughput_mbps:.2f} Mbps",
    )

    t4.metric(
        "Latency",
        f"{breakpoint_result.latency_ms:.2f} ms",
    )

    if breakpoint_result.status == "CRITICAL":

        st.error(
            "🔴 The simulated network crossed the "
            "critical-degradation boundary."
        )

    elif breakpoint_result.status == "DEGRADED":

        st.warning(
            "🟡 The simulated network is degraded "
            "at the identified threshold."
        )

    else:

        st.info(
            f"Threshold status: "
            f"{breakpoint_result.status}"
        )

    st.subheader(
        "Engineering Interpretation"
    )

    st.info(
        breakpoint_result.explanation
    )

    st.caption(
        "The breakpoint is a software-simulation result "
        "and requires real wireless test validation."
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "Wireless Autopilot — software prototype using simulated "
    "wireless telemetry and modeled outcomes. "
    "Real RF measurements are required for production validation."
)