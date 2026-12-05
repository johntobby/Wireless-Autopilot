"""Wireless Autopilot - Windows Wi-Fi Telemetry Collector.

Uses Windows Native Wi-Fi API via ctypes.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import platform
import subprocess
import time
from datetime import datetime
from typing import Any, Optional

from app.telemetry.models import (
    CollectionStatus,
    MetricSource,
    MetricValue,
    NetworkProbeResult,
    TelemetrySnapshot,
    AdapterNotFoundError,
    WlanServiceError,
    PermissionError,
    CollectionTimeoutError,
    ProbeError,
)

# Only run on Windows
if platform.system() != "Windows":
    raise ImportError("Windows Wi-Fi collector only works on Windows")


# ============================================================
# Windows Native Wi-Fi API Constants and Structures
# ============================================================

# WLAN API constants
WLAN_API_VERSION = 2
WLAN_MAX_NAME_LENGTH = 256
WLAN_MAX_PHY_TYPE_NUMBER = 34

# Interface state
wlan_interface_state_not_ready = 0
wlan_interface_state_connected = 1
wlan_interface_state_ad_hoc_network_formed = 2
wlan_interface_state_disconnecting = 3
wlan_interface_state_disconnected = 4
wlan_interface_state_associating = 5
wlan_interface_state_discovering = 6
wlan_interface_state_authenticating = 7

# Opcode values
WLAN_INTF_OPCODE_CURRENT_CONNECTION = 7
WLAN_INTF_OPCODE_CHANNEL_NUMBER = 8
WLAN_INTF_OPCODE_RSSI = 9
WLAN_INTF_OPCODE_CURRENT_OPERATION_MODE = 11
WLAN_INTF_OPCODE_SIGNAL_QUALITY = 12

# PHY types mapping (DOT11_PHY_TYPE enum values)
# https://learn.microsoft.com/en-us/windows/win32/nativewifi/dot11-phy-type
PHY_TYPE_MAP = {
    0: "Unknown",
    1: "802.11a",
    2: "802.11b",
    3: "802.11g",
    4: "802.11n",
    5: "802.11ac",
    6: "802.11ad",
    7: "802.11ax",
    8: "802.11be",
    # Additional values that Windows may return
    9: "802.11ah",
    10: "802.11ay",
    11: "802.11aj",
}

# WLAN_ASSOCIATION_ATTRIBUTES flags
WLAN_ASSOCIATION_FLAGS_AUTHENTICATED = 0x00000001
WLAN_ASSOCIATION_FLAGS_ASSOCIATED = 0x00000002


# ============================================================
# ctypes Structure Definitions
# ============================================================

class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.wintypes.DWORD),
        ("Data2", ctypes.wintypes.WORD),
        ("Data3", ctypes.wintypes.WORD),
        ("Data4", ctypes.wintypes.BYTE * 8),
    ]

    def to_string(self) -> str:
        d4 = bytes(self.Data4)
        return (
            f"{{{self.Data1:08X}-{self.Data2:04X}-{self.Data3:04X}-"
            f"{d4[0]:02X}{d4[1]:02X}-{d4[2]:02X}{d4[3]:02X}{d4[4]:02X}{d4[5]:02X}{d4[6]:02X}{d4[7]:02X}}}"
        )


class DOT11_SSID(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("uSSIDLength", ctypes.wintypes.ULONG),
        ("ucSSID", ctypes.wintypes.BYTE * 32),
    ]

    def to_string(self) -> str:
        if self.uSSIDLength > 0 and self.uSSIDLength <= 32:
            return bytes(self.ucSSID[:self.uSSIDLength]).decode("utf-8", errors="replace")
        return ""


class WLAN_INTERFACE_INFO(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("InterfaceGuid", GUID),
        ("strInterfaceDescription", ctypes.wintypes.WCHAR * 256),
        ("isState", ctypes.c_int),
    ]


class WLAN_INTERFACE_INFO_LIST(ctypes.Structure):
    _fields_ = [
        ("dwNumberOfItems", ctypes.wintypes.DWORD),
        ("dwIndex", ctypes.wintypes.DWORD),
        ("InterfaceInfo", WLAN_INTERFACE_INFO * 1),  # Variable length
    ]


# WLAN_ASSOCIATION_ATTRIBUTES structure
class WLAN_ASSOCIATION_ATTRIBUTES(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("dot11Ssid", DOT11_SSID),
        ("dot11BssType", ctypes.c_int),
        ("dot11PhyType", ctypes.c_int),
        ("uDot11PhyIndex", ctypes.wintypes.DWORD),
        ("wlanSignalQuality", ctypes.wintypes.ULONG),
        ("lRssi", ctypes.c_long),
        ("ulRxRate", ctypes.wintypes.ULONG),
        ("ulTxRate", ctypes.wintypes.ULONG),
    ]


class WLAN_SECURITY_ATTRIBUTES(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("bSecurityEnabled", ctypes.wintypes.BOOL),
        ("bOneXEnabled", ctypes.wintypes.BOOL),
        ("dot11AuthAlgorithm", ctypes.c_int),
        ("dot11CipherAlgorithm", ctypes.c_int),
    ]


class WLAN_CONNECTION_ATTRIBUTES(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("isState", ctypes.c_int),
        ("wlanConnectionMode", ctypes.c_int),
        ("strProfileName", ctypes.wintypes.WCHAR * 256),
        ("wlanAssociationAttributes", WLAN_ASSOCIATION_ATTRIBUTES),
        ("wlanSecurityAttributes", WLAN_SECURITY_ATTRIBUTES),
        ("dot11Ssid", DOT11_SSID),
        ("dot11BssType", ctypes.c_int),
        ("bSecurityEnabled", ctypes.wintypes.BOOL),
        ("wlanReasonCode", ctypes.wintypes.DWORD),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("ulAssociationTime", ctypes.c_ulonglong),
        ("ulAssociationTimeStamp", ctypes.c_ulonglong),
        ("ulRoamingStartTime", ctypes.c_ulonglong),
        ("ulRoamingEndTime", ctypes.c_ulonglong),
        ("ulAssociationEndTime", ctypes.c_ulonglong),
        ("dot11PhyType", ctypes.c_int),
        ("wlanSignalQuality", ctypes.wintypes.ULONG),
        ("lRssi", ctypes.c_long),
        ("ulRxRate", ctypes.wintypes.ULONG),
        ("ulTxRate", ctypes.wintypes.ULONG),
    ]


# ============================================================
# WLAN API Function Loading
# ============================================================

wlanapi = ctypes.windll.LoadLibrary("wlanapi.dll")

# Function prototypes
WlanOpenHandle = wlanapi.WlanOpenHandle
WlanOpenHandle.argtypes = [
    ctypes.wintypes.DWORD,
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.wintypes.DWORD),
    ctypes.POINTER(ctypes.wintypes.HANDLE),
]
WlanOpenHandle.restype = ctypes.wintypes.DWORD

WlanCloseHandle = wlanapi.WlanCloseHandle
WlanCloseHandle.argtypes = [
    ctypes.wintypes.HANDLE,
    ctypes.c_void_p,
]
WlanCloseHandle.restype = ctypes.wintypes.DWORD

WlanEnumInterfaces = wlanapi.WlanEnumInterfaces
WlanEnumInterfaces.argtypes = [
    ctypes.wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.POINTER(WLAN_INTERFACE_INFO_LIST)),
]
WlanEnumInterfaces.restype = ctypes.wintypes.DWORD

WlanQueryInterface = wlanapi.WlanQueryInterface
WlanQueryInterface.argtypes = [
    ctypes.wintypes.HANDLE,
    ctypes.POINTER(GUID),
    ctypes.c_int,
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.wintypes.DWORD),
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.c_void_p,
]
WlanQueryInterface.restype = ctypes.wintypes.DWORD

WlanFreeMemory = wlanapi.WlanFreeMemory
WlanFreeMemory.argtypes = [ctypes.c_void_p]
WlanFreeMemory.restype = None


# Error codes
ERROR_SUCCESS = 0
ERROR_INVALID_PARAMETER = 87
ERROR_NOT_FOUND = 1168
ERROR_ACCESS_DENIED = 5
ERROR_INVALID_HANDLE = 6
RPC_S_SERVER_UNAVAILABLE = 1722


# ============================================================
# Windows Wi-Fi Collector Class
# ============================================================

class WindowsWifiCollector:
    """Collects live Wi-Fi telemetry from Windows Native Wi-Fi API."""

    def __init__(self, timeout_ms: int = 5000):
        self.timeout_ms = timeout_ms
        self._handle: Optional[ctypes.wintypes.HANDLE] = None
        self._negotiated_version: int = 0
        self._initialized = False

    def __enter__(self) -> "WindowsWifiCollector":
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.cleanup()

    def initialize(self) -> None:
        """Open handle to WLAN service."""
        if self._initialized:
            return

        negotiated_version = ctypes.wintypes.DWORD()
        handle = ctypes.wintypes.HANDLE()

        result = WlanOpenHandle(
            WLAN_API_VERSION,
            None,
            ctypes.byref(negotiated_version),
            ctypes.byref(handle),
        )

        if result != ERROR_SUCCESS:
            if result == RPC_S_SERVER_UNAVAILABLE:
                raise WlanServiceError("Windows WLAN AutoConfig service is not running")
            elif result == ERROR_ACCESS_DENIED:
                raise PermissionError("Insufficient permissions to access WLAN API")
            else:
                raise WlanServiceError(f"WlanOpenHandle failed with error {result}")

        self._handle = handle
        self._negotiated_version = negotiated_version.value
        self._initialized = True

    def cleanup(self) -> None:
        """Close WLAN handle."""
        if self._handle:
            WlanCloseHandle(self._handle, None)
            self._handle = None
        self._initialized = False

    def _check_initialized(self) -> None:
        if not self._initialized or not self._handle:
            raise WlanServiceError("Collector not initialized. Call initialize() first.")

    def get_interfaces(self) -> list[dict]:
        """Enumerate all wireless interfaces."""
        self._check_initialized()

        pp_interface_list = ctypes.POINTER(WLAN_INTERFACE_INFO_LIST)()
        result = WlanEnumInterfaces(self._handle, None, ctypes.byref(pp_interface_list))

        if result != ERROR_SUCCESS:
            raise WlanServiceError(f"WlanEnumInterfaces failed with error {result}")

        try:
            interface_list = pp_interface_list.contents
            interfaces = []
            for i in range(interface_list.dwNumberOfItems):
                info = interface_list.InterfaceInfo[i]
                interfaces.append({
                    "guid": info.InterfaceGuid.to_string(),
                    "description": info.strInterfaceDescription,
                    "state": info.isState,
                })
            return interfaces
        finally:
            WlanFreeMemory(pp_interface_list)

    def get_connected_interface(self) -> Optional[dict]:
        """Get the first connected wireless interface."""
        interfaces = self.get_interfaces()
        for iface in interfaces:
            if iface["state"] == wlan_interface_state_connected:
                return iface
        return None

    def query_interface(
        self,
        interface_guid: GUID,
        opcode: int,
    ) -> tuple[Any, int]:
        """Query interface for specific opcode."""
        self._check_initialized()

        data_size = ctypes.wintypes.DWORD()
        data_ptr = ctypes.c_void_p()
        opcode_value = ctypes.c_int(opcode)

        result = WlanQueryInterface(
            self._handle,
            ctypes.byref(interface_guid),
            opcode_value,
            None,
            ctypes.byref(data_size),
            ctypes.byref(data_ptr),
            None,
        )

        if result != ERROR_SUCCESS:
            raise WlanServiceError(f"WlanQueryInterface (opcode={opcode}) failed with error {result}")

        try:
            # Cast to appropriate structure based on opcode
            if opcode == WLAN_INTF_OPCODE_CURRENT_CONNECTION:
                conn_attr = ctypes.cast(data_ptr, ctypes.POINTER(WLAN_CONNECTION_ATTRIBUTES)).contents
                return conn_attr, data_size.value
            elif opcode == WLAN_INTF_OPCODE_CHANNEL_NUMBER:
                channel = ctypes.cast(data_ptr, ctypes.POINTER(ctypes.wintypes.DWORD)).contents
                return channel.value, data_size.value
            elif opcode == WLAN_INTF_OPCODE_RSSI:
                rssi = ctypes.cast(data_ptr, ctypes.POINTER(ctypes.c_long)).contents
                return rssi.value, data_size.value
            elif opcode == WLAN_INTF_OPCODE_SIGNAL_QUALITY:
                quality = ctypes.cast(data_ptr, ctypes.POINTER(ctypes.wintypes.ULONG)).contents
                return quality.value, data_size.value
            else:
                return data_ptr, data_size.value
        finally:
            WlanFreeMemory(data_ptr)

    def collect_snapshot(self, include_probes: bool = True) -> TelemetrySnapshot:
        """Collect a complete telemetry snapshot."""
        start_time = time.perf_counter()
        snapshot = TelemetrySnapshot()

        try:
            # Get connected interface
            connected_iface = self.get_connected_interface()
            if not connected_iface:
                snapshot.connection_status = CollectionStatus.DISCONNECTED
                snapshot.warnings.append("No connected Wi-Fi interface found")
                return snapshot

            # Parse interface info
            iface_guid = GUID()
            iface_guid_str = connected_iface["guid"]
            # Parse GUID string
            parts = iface_guid_str.strip("{}").split("-")
            iface_guid.Data1 = int(parts[0], 16)
            iface_guid.Data2 = int(parts[1], 16)
            iface_guid.Data3 = int(parts[2], 16)
            d4 = bytes.fromhex(parts[3] + parts[4])
            for i, b in enumerate(d4):
                iface_guid.Data4[i] = b

            snapshot.interface_name = connected_iface["description"]
            snapshot.interface_guid = iface_guid_str
            snapshot.connection_status = CollectionStatus.CONNECTED

            # Query current connection
            conn_attr, _ = self.query_interface(iface_guid, WLAN_INTF_OPCODE_CURRENT_CONNECTION)

            # Connection state
            snapshot.connection_state = str(conn_attr.isState)

            # SSID - use association attributes SSID if available
            ssid_str = ""
            try:
                # Check if association attributes are populated
                assoc_attr = conn_attr.wlanAssociationAttributes
                if assoc_attr and assoc_attr.dot11Ssid.uSSIDLength > 0:
                    ssid_str = assoc_attr.dot11Ssid.to_string()
            except Exception:
                pass

            if not ssid_str:
                try:
                    if conn_attr.dot11Ssid.uSSIDLength > 0:
                        ssid_str = conn_attr.dot11Ssid.to_string()
                except Exception:
                    pass

            if ssid_str:
                snapshot.ssid = MetricValue(
                    value=ssid_str,
                    source=MetricSource.MEASURED,
                    description="Connected SSID"
                )
            else:
                snapshot.ssid = MetricValue("", MetricSource.UNAVAILABLE, "", "SSID not available")

            # BSSID - not directly exposed by Windows WLAN API
            snapshot.bssid = MetricValue("", MetricSource.UNAVAILABLE, "", "BSSID not directly exposed by Windows WLAN API")

            # Signal quality and RSSI - use association attributes if available
            try:
                assoc_attr = conn_attr.wlanAssociationAttributes
                if assoc_attr:
                    quality = assoc_attr.wlanSignalQuality
                    rssi = assoc_attr.lRssi
                    rx_rate = assoc_attr.ulRxRate / 1_000_000  # Convert from bps to Mbps
                    tx_rate = assoc_attr.ulTxRate / 1_000_000
                else:
                    quality = conn_attr.wlanSignalQuality
                    rssi = conn_attr.lRssi
                    rx_rate = conn_attr.ulRxRate / 1_000_000
                    tx_rate = conn_attr.ulTxRate / 1_000_000
            except Exception:
                quality = conn_attr.wlanSignalQuality
                rssi = conn_attr.lRssi
                rx_rate = conn_attr.ulRxRate / 1_000_000
                tx_rate = conn_attr.ulTxRate / 1_000_000

            # RSSI should be negative dBm - if positive, it's likely wrong
            if rssi > 0:
                # Windows sometimes returns RSSI as absolute value or wrong scale
                # Try to get from query_interface with RSSI opcode
                try:
                    rssi_alt, _ = self.query_interface(iface_guid, WLAN_INTF_OPCODE_RSSI)
                    if rssi_alt < 0:
                        rssi = rssi_alt
                except Exception:
                    pass

            snapshot.signal_quality_pct = MetricValue(
                value=quality,
                source=MetricSource.MEASURED,
                unit="%",
                description="Windows signal quality percentage"
            )

            # RSSI
            snapshot.rssi_dbm = MetricValue(
                value=rssi,
                source=MetricSource.MEASURED,
                unit="dBm",
                description="Received Signal Strength Indicator"
            )

            # Link rates
            snapshot.rx_link_rate_mbps = MetricValue(
                value=round(rx_rate, 1),
                source=MetricSource.MEASURED,
                unit="Mbps",
                description="Receive link rate"
            )
            snapshot.tx_link_rate_mbps = MetricValue(
                value=round(tx_rate, 1),
                source=MetricSource.MEASURED,
                unit="Mbps",
                description="Transmit link rate"
            )

            # Channel
            try:
                channel, _ = self.query_interface(iface_guid, WLAN_INTF_OPCODE_CHANNEL_NUMBER)
                snapshot.channel = MetricValue(
                    value=channel,
                    source=MetricSource.MEASURED,
                    unit="",
                    description="Current Wi-Fi channel"
                )
            except WlanServiceError:
                snapshot.channel = MetricValue("", MetricSource.UNAVAILABLE, "", "Channel query failed")

            # PHY type - try to get from association attributes first
            phy_type = 0
            try:
                assoc_attr = conn_attr.wlanAssociationAttributes
                if assoc_attr:
                    phy_type = assoc_attr.dot11PhyType
            except Exception:
                pass

            # Fallback to connection attributes
            if phy_type == 0:
                phy_type = conn_attr.dot11PhyType

            phy_name = PHY_TYPE_MAP.get(phy_type, f"Unknown ({phy_type})")
            snapshot.phy_type = MetricValue(
                value=phy_name,
                source=MetricSource.MEASURED,
                unit="",
                description="Wireless PHY type"
            )

            # Also try to get PHY type from operation mode opcode
            try:
                op_mode, _ = self.query_interface(iface_guid, WLAN_INTF_OPCODE_CURRENT_OPERATION_MODE)
                # Could parse operation mode if needed
            except Exception:
                pass

            # Link rates
            rx_rate = conn_attr.ulRxRate / 1_000_000  # Convert from bps to Mbps
            tx_rate = conn_attr.ulTxRate / 1_000_000
            snapshot.rx_link_rate_mbps = MetricValue(
                value=round(rx_rate, 1),
                source=MetricSource.MEASURED,
                unit="Mbps",
                description="Receive link rate"
            )
            snapshot.tx_link_rate_mbps = MetricValue(
                value=round(tx_rate, 1),
                source=MetricSource.MEASURED,
                unit="Mbps",
                description="Transmit link rate"
            )

            # Gateway discovery and probes
            if include_probes:
                self._collect_network_probes(snapshot)

        except Exception as e:
            snapshot.connection_status = CollectionStatus.COLLECTION_ERROR
            snapshot.warnings.append(f"Collection error: {e}")

        snapshot.collection_duration_ms = (time.perf_counter() - start_time) * 1000
        return snapshot

    def _collect_network_probes(self, snapshot: TelemetrySnapshot) -> None:
        """Collect network quality probes (gateway ping)."""
        gateway_ip = self._get_default_gateway()
        if not gateway_ip:
            snapshot.warnings.append("Could not determine default gateway")
            snapshot.gateway_ip = MetricValue("", MetricSource.UNAVAILABLE, "", "Default gateway not found")
            return

        snapshot.gateway_ip = MetricValue(
            value=gateway_ip,
            source=MetricSource.MEASURED,
            unit="",
            description="Default gateway IP"
        )

        # Probe gateway
        probe_result = self._ping_host(gateway_ip, count=4, timeout_ms=1000)
        snapshot.gateway_probe = probe_result

        # Optional external probe (8.8.8.8)
        try:
            ext_probe = self._ping_host("8.8.8.8", count=4, timeout_ms=2000)
            snapshot.external_probe = ext_probe
        except Exception as e:
            snapshot.external_probe = NetworkProbeResult(
                destination="8.8.8.8",
                timestamp=datetime.now(),
                error=str(e)
            )
            snapshot.warnings.append(f"External probe failed: {e}")

    def _get_default_gateway(self) -> Optional[str]:
        """Get default IPv4 gateway using Windows route command."""
        try:
            result = subprocess.run(
                ["route", "print", "0.0.0.0"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    if "0.0.0.0" in line and "0.0.0.0" in line.split()[0]:
                        parts = line.split()
                        if len(parts) >= 3:
                            return parts[2]
        except Exception:
            pass
        return None

    def _ping_host(
        self,
        host: str,
        count: int = 4,
        timeout_ms: int = 1000,
    ) -> NetworkProbeResult:
        """Execute ping and return structured result."""
        timestamp = datetime.now()

        try:
            # Use Windows ping command
            result = subprocess.run(
                ["ping", "-n", str(count), "-w", str(timeout_ms), host],
                capture_output=True,
                text=True,
                timeout=10,
            )

            probe = NetworkProbeResult(
                destination=host,
                timestamp=timestamp,
            )

            if result.returncode == 0:
                output = result.stdout
                probe.packets_sent = count

                # Parse Windows ping output
                import re

                # Packets sent/received
                sent_match = re.search(r"Sent = (\d+)", output)
                recv_match = re.search(r"Received = (\d+)", output)
                if sent_match:
                    probe.packets_sent = int(sent_match.group(1))
                if recv_match:
                    probe.packets_received = int(recv_match.group(1))

                # Latency
                min_match = re.search(r"Minimum = (\d+)ms", output)
                avg_match = re.search(r"Average = (\d+)ms", output)
                max_match = re.search(r"Maximum = (\d+)ms", output)
                if min_match:
                    probe.min_latency_ms = float(min_match.group(1))
                if avg_match:
                    probe.avg_latency_ms = float(avg_match.group(1))
                if max_match:
                    probe.max_latency_ms = float(max_match.group(1))

                # Packet loss
                loss_match = re.search(r"Lost = (\d+) \((\d+)% loss\)", output)
                if loss_match:
                    probe.packet_loss_pct = float(loss_match.group(2))

            else:
                probe.error = f"Ping failed with return code {result.returncode}"
                probe.packet_loss_pct = 100.0

            return probe

        except subprocess.TimeoutExpired:
            return NetworkProbeResult(
                destination=host,
                timestamp=timestamp,
                error="Ping timeout",
            )
        except Exception as e:
            return NetworkProbeResult(
                destination=host,
                timestamp=timestamp,
                error=str(e),
            )


def create_collector() -> Optional[WindowsWifiCollector]:
    """Factory function to create collector, returns None on non-Windows."""
    if platform.system() == "Windows":
        return WindowsWifiCollector()
    return None