"""Wireless Autopilot - Telemetry Data Models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class MetricSource(Enum):
    """Source/provenance of a telemetry metric."""

    MEASURED = "MEASURED"
    UNAVAILABLE = "UNAVAILABLE"
    ERROR = "ERROR"
    ESTIMATED = "ESTIMATED"


class CollectionStatus(Enum):
    """Overall status of a telemetry collection attempt."""

    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"
    MONITORING = "MONITORING"
    DATA_UNAVAILABLE = "DATA_UNAVAILABLE"
    COLLECTION_ERROR = "COLLECTION_ERROR"


@dataclass
class MetricValue:
    """A single telemetry metric with source tracking."""

    value: Any
    source: MetricSource
    unit: str = ""
    description: str = ""

    def is_available(self) -> bool:
        return self.source == MetricSource.MEASURED

    def __str__(self) -> str:
        if self.source == MetricSource.MEASURED:
            return f"{self.value} {self.unit}".strip()
        return f"[{self.source.value}]"


@dataclass
class NetworkProbeResult:
    """Result of a network quality probe (ICMP ping)."""

    destination: str
    timestamp: datetime
    packets_sent: int = 0
    packets_received: int = 0
    min_latency_ms: Optional[float] = None
    avg_latency_ms: Optional[float] = None
    max_latency_ms: Optional[float] = None
    packet_loss_pct: float = 0.0
    error: Optional[str] = None

    @property
    def packet_loss_percent(self) -> float:
        if self.packets_sent == 0:
            return 0.0
        return ((self.packets_sent - self.packets_received) / self.packets_sent) * 100

    @property
    def success(self) -> bool:
        return self.error is None and self.packets_received > 0


@dataclass
class TelemetrySnapshot:
    """Complete telemetry snapshot from a single collection cycle."""

    timestamp: datetime = field(default_factory=datetime.now)
    os: str = "Windows"
    interface_name: str = ""
    interface_guid: str = ""

    # Connection state
    connection_state: str = ""
    connection_status: CollectionStatus = CollectionStatus.DATA_UNAVAILABLE

    # Connection identifiers
    ssid: MetricValue = field(default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE))
    bssid: MetricValue = field(default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE))

    # Signal information
    signal_quality_pct: MetricValue = field(
        default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE, "%", "Windows signal quality percentage")
    )
    rssi_dbm: MetricValue = field(
        default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE, "dBm", "Received Signal Strength Indicator")
    )

    # Channel and PHY
    channel: MetricValue = field(
        default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE, "", "Current Wi-Fi channel")
    )
    phy_type: MetricValue = field(
        default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE, "", "Wireless PHY type (802.11 standard)")
    )

    # Link rates
    rx_link_rate_mbps: MetricValue = field(
        default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE, "Mbps", "Receive link rate")
    )
    tx_link_rate_mbps: MetricValue = field(
        default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE, "Mbps", "Transmit link rate")
    )

    # Network quality probes
    gateway_ip: MetricValue = field(
        default_factory=lambda: MetricValue("", MetricSource.UNAVAILABLE, "", "Default gateway IP")
    )
    gateway_probe: Optional[NetworkProbeResult] = None
    external_probe: Optional[NetworkProbeResult] = None

    # Collection metadata
    warnings: list[str] = field(default_factory=list)
    collection_duration_ms: float = 0.0

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, MetricValue):
                result[key] = {
                    "value": value.value,
                    "source": value.source.value,
                    "unit": value.unit,
                    "description": value.description,
                }
            elif isinstance(value, NetworkProbeResult):
                if value:
                    result[key] = {
                        "destination": value.destination,
                        "timestamp": value.timestamp.isoformat(),
                        "packets_sent": value.packets_sent,
                        "packets_received": value.packets_received,
                        "min_latency_ms": value.min_latency_ms,
                        "avg_latency_ms": value.avg_latency_ms,
                        "max_latency_ms": value.max_latency_ms,
                        "packet_loss_pct": value.packet_loss_pct,
                        "error": value.error,
                    }
                else:
                    result[key] = None
            elif isinstance(value, datetime):
                result[key] = value.isoformat()
            elif isinstance(value, Enum):
                result[key] = value.value
            elif isinstance(value, list):
                result[key] = value
            else:
                result[key] = value
        return result

    def get_available_metrics(self) -> dict[str, Any]:
        """Return only metrics that were successfully measured."""
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, MetricValue) and value.is_available():
                result[key] = {"value": value.value, "unit": value.unit}
            elif isinstance(value, NetworkProbeResult) and value and value.success:
                result[key] = {
                    "avg_latency_ms": value.avg_latency_ms,
                    "packet_loss_pct": value.packet_loss_pct,
                }
        return result

    def get_missing_metrics(self) -> list[str]:
        """Return list of metrics that are unavailable or errored."""
        missing = []
        for key, value in self.__dict__.items():
            if isinstance(value, MetricValue) and value.source != MetricSource.MEASURED:
                missing.append(key)
            elif isinstance(value, NetworkProbeResult) and (value is None or not value.success):
                missing.append(key)
        return missing


class TelemetryException(Exception):
    """Base exception for telemetry collection errors."""

    pass


class AdapterNotFoundError(TelemetryException):
    """No Wi-Fi adapter found."""

    pass


class WlanServiceError(TelemetryException):
    """Windows WLAN service unavailable."""

    pass


class PermissionError(TelemetryException):
    """Insufficient permissions for WLAN API."""

    pass


class CollectionTimeoutError(TelemetryException):
    """Collection operation timed out."""

    pass


class ProbeError(TelemetryException):
    """Network probe failed."""

    pass