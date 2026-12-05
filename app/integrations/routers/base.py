"""Base classes for router adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class DataSource(Enum):
    """Source of router data."""
    ROUTER_API = "ROUTER_API"
    SNMP = "SNMP"
    UPNP = "UPNP"
    WEB_SCRAPE = "WEB_SCRAPE"


@dataclass
class RouterInfo:
    """Router identity and metadata."""
    manufacturer: str = ""
    model: str = ""
    firmware_version: str = ""
    serial_number: str = ""
    mac_address: str = ""
    uptime_seconds: int = 0
    last_seen: datetime = field(default_factory=datetime.now)
    data_source: DataSource = DataSource.ROUTER_API
    raw_data: dict = field(default_factory=dict)


@dataclass
class ConnectedDevice:
    """A device connected to the router."""
    ip_address: str = ""
    mac_address: str = ""
    hostname: str = ""
    connection_type: str = ""  # "wireless", "ethernet", "unknown"
    ssid: str = ""  # For wireless clients
    band: str = ""  # "2.4GHz", "5GHz", "6GHz"
    signal_strength: int = 0  # dBm or percentage
    rx_bytes: int = 0
    tx_bytes: int = 0
    last_active: Optional[datetime] = None
    is_authorized: bool = True
    data_source: DataSource = DataSource.ROUTER_API
    raw_data: dict = field(default_factory=dict)

    def to_safe_dict(self, redact_mac: bool = True) -> dict:
        """Return dict with optional MAC redaction for privacy."""
        result = {
            "ip_address": self.ip_address,
            "mac_address": self._redact_mac(self.mac_address) if redact_mac else self.mac_address,
            "hostname": self.hostname,
            "connection_type": self.connection_type,
            "ssid": self.ssid,
            "band": self.band,
            "signal_strength": self.signal_strength,
            "rx_bytes": self.rx_bytes,
            "tx_bytes": self.tx_bytes,
            "last_active": self.last_active.isoformat() if self.last_active else None,
            "is_authorized": self.is_authorized,
            "data_source": self.data_source.value,
        }
        return result

    @staticmethod
    def _redact_mac(mac: str) -> str:
        """Redact MAC address for privacy (show only first 3 octets)."""
        parts = mac.replace("-", ":").split(":")
        if len(parts) == 6:
            return ":".join(parts[:3] + ["XX", "XX", "XX"])
        return mac


@dataclass
class RadioInfo:
    """Wireless radio information."""
    radio_id: str = ""
    band: str = ""  # "2.4GHz", "5GHz", "6GHz"
    enabled: bool = False
    channel: int = 0
    channel_width: str = ""  # "20MHz", "40MHz", "80MHz", "160MHz"
    tx_power: int = 0  # dBm
    ssid: str = ""
    bssid: str = ""
    encryption: str = ""
    connected_clients: int = 0
    channel_utilization: float = 0.0  # percentage
    rx_bytes: int = 0
    tx_bytes: int = 0
    rx_errors: int = 0
    tx_errors: int = 0
    data_source: DataSource = DataSource.ROUTER_API
    raw_data: dict = field(default_factory=dict)


@dataclass
class RouterCapabilities:
    """What this router adapter can do."""
    get_router_info: bool = False
    get_connected_devices: bool = False
    get_radio_info: bool = False
    get_wan_info: bool = False
    get_system_stats: bool = False
    supports_auth: bool = False
    auth_type: str = ""  # "basic", "form", "token", "cert"
    requires_auth: bool = True


class RouterAdapter(ABC):
    """Abstract base class for router adapters."""

    def __init__(self, host: str, username: str = "", password: str = "", **kwargs):
        self.host = host
        self.username = username
        self.password = password
        self.kwargs = kwargs
        self._session = None
        self._authenticated = False
        self._last_error: Optional[str] = None

    @property
    @abstractmethod
    def manufacturer(self) -> str:
        """Router manufacturer name."""
        pass

    @property
    @abstractmethod
    def supported_models(self) -> list[str]:
        """List of supported model identifiers."""
        pass

    @property
    @abstractmethod
    def capabilities(self) -> RouterCapabilities:
        """What this adapter can do."""
        pass

    @abstractmethod
    def authenticate(self) -> bool:
        """Attempt authentication. Returns True on success."""
        pass

    @abstractmethod
    def get_router_info(self) -> RouterInfo:
        """Get router identity and metadata."""
        pass

    @abstractmethod
    def get_connected_devices(self) -> list[ConnectedDevice]:
        """Get list of connected devices."""
        pass

    @abstractmethod
    def get_radio_info(self) -> list[RadioInfo]:
        """Get wireless radio information."""
        pass

    def get_wan_info(self) -> dict:
        """Get WAN connection info. Override if supported."""
        return {}

    def get_system_stats(self) -> dict:
        """Get system statistics (CPU, memory, etc.). Override if supported."""
        return {}

    def is_available(self) -> bool:
        """Check if router is reachable."""
        import socket
        try:
            sock = socket.create_connection((self.host, 80), timeout=3)
            sock.close()
            return True
        except Exception:
            return False

    def get_last_error(self) -> Optional[str]:
        return self._last_error

    def close(self):
        """Clean up resources."""
        if self._session:
            try:
                self._session.close()
            except Exception:
                pass
            self._session = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()