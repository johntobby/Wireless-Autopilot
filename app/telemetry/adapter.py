"""Wireless Autopilot - Live Telemetry Adapter.

Adapts live Windows Wi-Fi telemetry to the existing diagnostic pipeline.
"""

from __future__ import annotations

import pandas as pd
from datetime import datetime
from typing import Any, Optional

from app.telemetry.models import TelemetrySnapshot, MetricSource


# Mapping from live telemetry to simulation schema
LIVE_TO_SIMULATION_MAP = {
    "rssi_dbm": "rssi_dbm",
    "signal_quality_pct": "signal_quality_pct",
    "channel": "channel",
    "phy_type": "band",  # Approximate mapping
    "rx_link_rate_mbps": "throughput_mbps",  # Not the same, but related
    "tx_link_rate_mbps": "throughput_mbps",
    "gateway_probe.avg_latency_ms": "latency_ms",
    "gateway_probe.packet_loss_pct": "packet_loss_pct",
}


def snapshot_to_simulation_row(
    snapshot: Any,
    noise_floor_dbm: float = -95.0,
) -> pd.Series:
    """
    Convert a live TelemetrySnapshot to a pandas Series compatible with
    the existing simulation-based diagnostic pipeline.

    Missing metrics are marked as NaN with availability tracking.
    """
    from app.telemetry.models import MetricValue

    row = {}

    # Direct mappings where available
    def get_metric(key: str, default=float("nan")):
        metric = getattr(snapshot, key, None)
        if isinstance(metric, MetricValue):
            if metric.is_available():
                return metric.value
        return default

    # Required fields for simulation pipeline
    row["band"] = get_metric("phy_type", "Unknown")
    row["channel"] = get_metric("channel", 1)
    row["bandwidth_mhz"] = 80  # Unknown from live data
    row["clients"] = 1  # Single client (this laptop)
    row["rssi_dbm"] = get_metric("rssi_dbm", -70.0)
    row["noise_floor_dbm"] = noise_floor_dbm
    row["snr_db"] = get_metric("snr_db", get_metric("signal_quality_pct", 50.0))  # Approximation
    row["channel_utilization_pct"] = float("nan")  # Not available from Windows client
    row["retry_rate_pct"] = float("nan")  # Not available
    row["packet_loss_pct"] = float("nan")  # Not directly available
    row["mcs"] = float("nan")  # Not available
    row["throughput_mbps"] = get_metric("rx_link_rate_mbps", 0.0)
    row["latency_ms"] = get_metric("latency_ms", float("nan"))
    row["quality_score"] = float("nan")  # Computed by health engine

    # Add gateway probe data if available
    if hasattr(snapshot, "gateway_probe") and snapshot.gateway_probe and snapshot.gateway_probe.success:
        row["latency_ms"] = snapshot.gateway_probe.avg_latency_ms
        row["packet_loss_pct"] = snapshot.gateway_probe.packet_loss_pct

    # Compute SNR if we have both RSSI and noise floor
    if "rssi_dbm" in row and row["rssi_dbm"] != float("nan"):
        row["snr_db"] = row["rssi_dbm"] - noise_floor_dbm

    return pd.Series(row)


class LiveTelemetryAdapter:
    """Adapter to integrate live Windows Wi-Fi telemetry with the diagnostic pipeline."""

    def __init__(self):
        self._collector: Optional[Any] = None
        self._last_snapshot = None
        self._monitoring = False
        self._collector_task = None

    def _get_windows_collector_class(self):
        """Lazy import of WindowsWifiCollector - only on Windows."""
        import platform
        if platform.system() != "Windows":
            raise RuntimeError("WindowsWifiCollector is only available on Windows")
        from app.telemetry.windows_wifi import WindowsWifiCollector
        return WindowsWifiCollector

    def __enter__(self):
        if not self.is_windows():
            raise RuntimeError("LiveTelemetryAdapter only works on Windows")
        collector_class = self._get_windows_collector_class()
        self._collector = collector_class()
        self._collector.__enter__()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._collector:
            self._collector.__exit__(None, None, None)

    def is_windows(self) -> bool:
        import platform
        return platform.system() == "Windows"

    def collect_once(self, include_probes: bool = True) -> Optional[Any]:
        """Collect a single telemetry snapshot."""
        if not self.is_windows():
            return None

        if not self._collector:
            collector_class = self._get_windows_collector_class()
            self._collector = collector_class()
            self._collector.__enter__()

        snapshot = self._collector.collect_snapshot(include_probes=include_probes)
        self._last_snapshot = snapshot
        return snapshot

    def get_last_snapshot(self):
        return self._last_snapshot

    def get_available_metrics(self) -> dict:
        """Return dict of available metrics from last collection."""
        if self._last_snapshot:
            return self._last_snapshot.get_available_metrics()
        return {}

    def get_missing_metrics(self) -> list[str]:
        """Return list of unavailable metrics from last collection."""
        if self._last_snapshot:
            return self._last_snapshot.get_missing_metrics()
        return []

    def to_simulation_row(self, noise_floor_dbm: float = -95.0) -> Optional[pd.Series]:
        """Convert last snapshot to simulation-compatible row."""
        if self._last_snapshot:
            return snapshot_to_simulation_row(self._last_snapshot, noise_floor_dbm)
        return None

    def get_collection_status(self):
        """Get current collection status."""
        if self._last_snapshot:
            return self._last_snapshot.connection_status
        return None


def create_live_adapter():
    """Factory to create adapter (returns None on non-Windows, raises on Windows without collector)."""
    import platform
    if platform.system() == "Windows":
        return LiveTelemetryAdapter()
    return None