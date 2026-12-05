"""Wireless Autopilot - Windows Wi-Fi Telemetry Collector.

Uses Windows Native Wi-Fi API via ctypes.
Structures match Windows SDK (wlanapi.h) exactly with default alignment.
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

# Interface state (from WLAN_INTERFACE_STATE enum)
WLAN_INTERFACE_STATE_NOT_READY = 0
WLAN_INTERFACE_STATE_CONNECTED = 1
WLAN_INTERFACE_STATE_AD_HOC_NETWORK_FORMED = 2
WLAN_INTERFACE_STATE_DISCONNECTING = 3
WLAN_INTERFACE_STATE_DISCONNECTED = 4
WLAN_INTERFACE_STATE_ASSOCIATING = 5
WLAN_INTERFACE_STATE_DISCOVERING = 6
WLAN_INTERFACE_STATE_AUTHENTICATING = 7

# Opcode values (from WLAN_INTF_OPCODE enum)
WLAN_INTF_OPCODE_AUTOCONF_ENABLED = 1
WLAN_INTF_OPCODE_BACKGROUND_SCAN_ENABLED = 2
WLAN_INTF_OPCODE_MEDIA_STREAMING_MODE = 3
WLAN_INTF_OPCODE_RADIO_STATE = 4
WLAN_INTF_OPCODE_BSS_TYPE = 5
WLAN_INTF_OPCODE_INTERFACE_STATE = 6
WLAN_INTF_OPCODE_CURRENT_CONNECTION = 7
WLAN_INTF_OPCODE_CHANNEL_NUMBER = 8
WLAN_INTF_OPCODE_SUPPORTED_INFRASTRUCTURE_AUTH_CIPHER_PAIRS = 9
WLAN_INTF_OPCODE_CURRENT_OPERATION_MODE = 11
WLAN_INTF_OPCODE_REALTIME_CONNECTION_QUALITY = 0x10000102  # MSM section start + 2

# MSM opcodes
WLAN_INTF_OPCODE_MSM_START = 0x10000100
WLAN_INTF_OPCODE_STATISTICS = 0x10000101
WLAN_INTF_OPCODE_RSSI = 0x10000102  # Returns signed LONG (dBm)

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

# BSS types (DOT11_BSS_TYPE)
DOT11_BSS_TYPE_INFRASTRUCTURE = 1
DOT11_BSS_TYPE_INDEPENDENT = 2
DOT11_BSS_TYPE_ANY = 3

BSS_TYPE_MAP = {
    1: "Infrastructure",
    2: "Independent (Ad-Hoc)",
    3: "Any",
}

# ============================================================
# ctypes Structure Definitions (DEFAULT ALIGNMENT - no _pack_)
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
    _fields_ = [
        ("uSSIDLength", ctypes.wintypes.ULONG),
        ("ucSSID", ctypes.wintypes.BYTE * 32),
    ]

    def to_string(self) -> str:
        if self.uSSIDLength > 0 and self.uSSIDLength <= 32:
            return bytes(self.ucSSID[:self.uSSIDLength]).decode("utf-8", errors="replace")
        return ""


class WLAN_INTERFACE_INFO(ctypes.Structure):
    _fields_ = [
        ("InterfaceGuid", GUID),
        ("strInterfaceDescription", ctypes.wintypes.WCHAR * WLAN_MAX_NAME_LENGTH),
        ("isState", ctypes.c_int),
    ]


class WLAN_INTERFACE_INFO_LIST(ctypes.Structure):
    _fields_ = [
        ("dwNumberOfItems", ctypes.wintypes.DWORD),
        ("dwIndex", ctypes.wintypes.DWORD),
        ("InterfaceInfo", WLAN_INTERFACE_INFO * 1),  # Variable length
    ]


# WLAN_ASSOCIATION_ATTRIBUTES - matches SDK exactly
# Unit for Rx/Tx rate is Kbits/second per SDK comment
class WLAN_ASSOCIATION_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("dot11Ssid", DOT11_SSID),           # 36 bytes (4 + 32)
        ("dot11BssType", ctypes.c_int),      # 4 bytes
        ("dot11Bssid", ctypes.wintypes.BYTE * 6),  # 6 bytes
        # 2 bytes implicit padding to align next field on 4-byte boundary
        ("dot11PhyType", ctypes.c_int),      # 4 bytes
        ("uDot11PhyIndex", ctypes.wintypes.DWORD),  # 4 bytes
        ("wlanSignalQuality", ctypes.wintypes.ULONG),  # 4 bytes (0-100)
        ("ulRxRate", ctypes.wintypes.ULONG),  # 4 bytes (Kbits/sec)
        ("ulTxRate", ctypes.wintypes.ULONG),  # 4 bytes (Kbits/sec)
    ]
    # Total: 36 + 4 + 6 + 2(pad) + 4 + 4 + 4 + 4 + 4 = 68 bytes


class WLAN_SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("bSecurityEnabled", ctypes.wintypes.BOOL),
        ("bOneXEnabled", ctypes.wintypes.BOOL),
        ("dot11AuthAlgorithm", ctypes.c_int),
        ("dot11CipherAlgorithm", ctypes.c_int),
    ]
    # Total: 4 + 4 + 4 + 4 = 16 bytes


# WLAN_CONNECTION_ATTRIBUTES - matches SDK exactly
# SDK: embedded structures, NOT pointers
class WLAN_CONNECTION_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("isState", ctypes.c_int),                                    # 4
        ("wlanConnectionMode", ctypes.c_int),                         # 4
        ("strProfileName", ctypes.wintypes.WCHAR * WLAN_MAX_NAME_LENGTH),  # 512
        ("wlanAssociationAttributes", WLAN_ASSOCIATION_ATTRIBUTES),   # 68
        ("wlanSecurityAttributes", WLAN_SECURITY_ATTRIBUTES),         # 16
    ]
    # Total: 4 + 4 + 512 + 68 + 16 = 604 bytes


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
            if iface["state"] == WLAN_INTERFACE_STATE_CONNECTED:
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
            if opcode == WLAN_INTF_OPCODE_CHANNEL_NUMBER:
                channel = ctypes.cast(data_ptr, ctypes.POINTER(ctypes.wintypes.DWORD)).contents
                return channel.value, data_size.value
            elif opcode == WLAN_INTF_OPCODE_CURRENT_CONNECTION:
                conn_attr = ctypes.cast(data_ptr, ctypes.POINTER(WLAN_CONNECTION_ATTRIBUTES)).contents
                return conn_attr, data_size.value
            elif opcode == WLAN_INTF_OPCODE_RSSI:
                rssi = ctypes.cast(data_ptr, ctypes.POINTER(ctypes.c_long)).contents
                return rssi.value, data_size.value
            elif opcode == WLAN_INTF_OPCODE_STATISTICS:
                # Return raw bytes for statistics parsing
                raw_bytes = ctypes.string_at(data_ptr, data_size.value)
                return raw_bytes, data_size.value
            elif opcode == WLAN_INTF_OPCODE_REALTIME_CONNECTION_QUALITY:
                raw_bytes = ctypes.string_at(data_ptr, data_size.value)
                return raw_bytes, data_size.value
            else:
                return data_ptr, data_size.value
        finally:
            WlanFreeMemory(data_ptr)

    def collect_snapshot(self, include_probes: bool = True) -> TelemetrySnapshot:
        """Collect a complete telemetry snapshot using correct SDK structures.

        Uses:
        - WLAN_INTF_OPCODE_CURRENT_CONNECTION (7) for connection attributes (embedded struct)
        - WLAN_INTF_OPCODE_CHANNEL_NUMBER (8) for channel
        - WLAN_INTF_OPCODE_RSSI (0x10000102) for RSSI in dBm
        - WLAN_INTF_OPCODE_STATISTICS (0x10000101) for retry counters
        - WLAN_INTF_OPCODE_REALTIME_CONNECTION_QUALITY (0x10000102) for live rates
        """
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

            # Query current connection (embedded structure, 604 bytes)
            conn_attr, _ = self.query_interface(iface_guid, WLAN_INTF_OPCODE_CURRENT_CONNECTION)

            # Connection state
            snapshot.connection_state = str(conn_attr.isState)

            # Extract association attributes (embedded)
            assoc = conn_attr.wlanAssociationAttributes

            # SSID
            ssid_str = assoc.dot11Ssid.to_string()
            if ssid_str:
                snapshot.ssid = MetricValue(
                    value=ssid_str,
                    source=MetricSource.MEASURED,
                    description="Connected SSID"
                )
            else:
                # Fallback: profile name
                profile_name = conn_attr.strProfileName.rstrip('\x00')
                if profile_name:
                    snapshot.ssid = MetricValue(
                        value=profile_name,
                        source=MetricSource.MEASURED,
                        description="Connected SSID (from profile name)"
                    )
                else:
                    snapshot.ssid = MetricValue("", MetricSource.UNAVAILABLE, "", "SSID not available")

            # BSSID (6 bytes in association attributes)
            try:
                bssid_bytes = bytes(assoc.dot11Bssid)
                if any(b != 0 for b in bssid_bytes):
                    bssid_str = ":".join(f"{b:02X}" for b in bssid_bytes)
                    snapshot.bssid = MetricValue(
                        value=bssid_str,
                        source=MetricSource.MEASURED,
                        description="BSSID"
                    )
                else:
                    snapshot.bssid = MetricValue("", MetricSource.UNAVAILABLE, "", "BSSID not available")
            except Exception:
                snapshot.bssid = MetricValue("", MetricSource.UNAVAILABLE, "", "BSSID parsing failed")

            # Signal quality (0-100 percentage)
            quality = assoc.wlanSignalQuality
            snapshot.signal_quality_pct = MetricValue(
                value=quality,
                source=MetricSource.MEASURED if quality > 0 else MetricSource.UNAVAILABLE,
                unit="%",
                description="Windows signal quality percentage"
            )

            # PHY type
            phy_type = assoc.dot11PhyType
            phy_name = PHY_TYPE_MAP.get(phy_type, f"Unknown ({phy_type})")
            snapshot.phy_type = MetricValue(
                value=phy_name,
                source=MetricSource.MEASURED if phy_type in PHY_TYPE_MAP else MetricSource.UNAVAILABLE,
                unit="",
                description="Wireless PHY type"
            )

            # Link rates (Kbits/sec -> Mbps)
            rx_rate_mbps = assoc.ulRxRate / 1000.0
            tx_rate_mbps = assoc.ulTxRate / 1000.0
            snapshot.rx_link_rate_mbps = MetricValue(
                value=round(rx_rate_mbps, 1) if assoc.ulRxRate > 0 else "",
                source=MetricSource.MEASURED if assoc.ulRxRate > 0 else MetricSource.UNAVAILABLE,
                unit="Mbps",
                description="Receive link rate (from association attributes)"
            )
            snapshot.tx_link_rate_mbps = MetricValue(
                value=round(tx_rate_mbps, 1) if assoc.ulTxRate > 0 else "",
                source=MetricSource.MEASURED if assoc.ulTxRate > 0 else MetricSource.UNAVAILABLE,
                unit="Mbps",
                description="Transmit link rate (from association attributes)"
            )

            # Query channel
            try:
                channel, _ = self.query_interface(iface_guid, WLAN_INTF_OPCODE_CHANNEL_NUMBER)
                snapshot.channel = MetricValue(
                    value=channel,
                    source=MetricSource.MEASURED if channel > 0 else MetricSource.UNAVAILABLE,
                    unit="",
                    description="Current Wi-Fi channel"
                )
            except WlanServiceError:
                snapshot.channel = MetricValue("", MetricSource.UNAVAILABLE, "", "Channel query failed")

            # Query RSSI (signed LONG, dBm)
            try:
                rssi, _ = self.query_interface(iface_guid, WLAN_INTF_OPCODE_RSSI)
                rssi = int(rssi)
                if rssi < 0:
                    snapshot.rssi_dbm = MetricValue(
                        value=rssi,
                        source=MetricSource.MEASURED,
                        unit="dBm",
                        description="Received Signal Strength Indicator"
                    )
                else:
                    snapshot.rssi_dbm = MetricValue(
                        "",
                        MetricSource.UNAVAILABLE,
                        "dBm",
                        f"RSSI returned invalid positive value ({rssi} dBm)"
                    )
                    snapshot.warnings.append(f"RSSI returned invalid positive value ({rssi} dBm)")
            except WlanServiceError as e:
                snapshot.rssi_dbm = MetricValue("", MetricSource.UNAVAILABLE, "dBm", f"RSSI query failed: {e}")
                snapshot.warnings.append(f"RSSI query failed: {e}")

            # Query statistics for retry counters
            retry_rate_pct = None
            try:
                stats_raw, _ = self.query_interface(iface_guid, WLAN_INTF_OPCODE_STATISTICS)
                # WLAN_PHY_FRAME_STATISTICS structure - parse first few fields
                # ullTransmittedFrameCount (8) + ullMulticastTransmittedFrameCount (8) +
                # ullFailedCount (8) + ullRetryCount (8) + ullMultipleRetryCount (8) + ...
                if len(stats_raw) >= 40:
                    tx_frames = int.from_bytes(stats_raw[0:8], 'little')
                    retry_count = int.from_bytes(stats_raw[24:32], 'little')
                    multi_retry_count = int.from_bytes(stats_raw[32:40], 'little')
                    if tx_frames > 0:
                        total_retries = retry_count + multi_retry_count
                        retry_rate_pct = round((total_retries / tx_frames) * 100, 2)
                        snapshot.warnings.append(f"Retry rate: {retry_rate_pct}% ({total_retries} retries / {tx_frames} frames)")
            except WlanServiceError as e:
                snapshot.warnings.append(f"Statistics query failed: {e}")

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
                    if "0.0.0.0" in line and line.strip().startswith("0.0.0.0"):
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