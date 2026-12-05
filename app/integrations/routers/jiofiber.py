"""JioFiber JIDU6601 router adapter.

Implements read-only monitoring for JioFiber stock firmware.
"""

from __future__ import annotations

import json
import re
import requests
from typing import Any, Optional

from app.integrations.routers.base import (
    RouterAdapter,
    RouterInfo,
    ConnectedDevice,
    RadioInfo,
    RouterCapabilities,
    DataSource,
)


class JioFiberAdapter(RouterAdapter):
    """Adapter for JioFiber JIDU6601 router (stock firmware)."""

    # Known firmware patterns
    FIRMWARE_PREFIX = "SPEDJIO_JIDU6601_R"

    def __init__(self, host: str, username: str = "admin", password: str = "", **kwargs):
        super().__init__(host, username, password, **kwargs)
        self.base_url = f"http://{host}"
        self.session = requests.Session()
        self.session.timeout = 10
        self._csrf_token = None

    @property
    def manufacturer(self) -> str:
        return "JioFiber"

    @property
    def supported_models(self) -> list[str]:
        return ["JIDU6601"]

    @property
    def capabilities(self) -> RouterCapabilities:
        return RouterCapabilities(
            get_router_info=True,
            get_connected_devices=True,
            get_radio_info=True,
            get_wan_info=False,  # Not available on stock firmware
            get_system_stats=False,
            supports_auth=True,
            auth_type="form",
            requires_auth=True,
        )

    def authenticate(self) -> bool:
        """
        Authenticate with router.

        JioFiber stock firmware uses form-based login.
        Returns True if successful.
        """
        try:
            # First, get login page to extract CSRF token if needed
            login_page = self.session.get(f"{self.base_url}/login.html", timeout=5)
            if login_page.status_code == 200:
                # Try to extract CSRF token
                csrf_match = re.search(r'name=["\']csrf_token["\']\s+value=["\']([^"\']+)', login_page.text)
                if csrf_match:
                    self._csrf_token = csrf_match.group(1)

            # Try login
            login_data = {
                "username": self.username,
                "password": self.password,
            }
            if self._csrf_token:
                login_data["csrf_token"] = self._csrf_token

            login_response = self.session.post(
                f"{self.base_url}/goform/login",
                data=login_data,
                timeout=10,
                allow_redirects=True
            )

            # Check if login succeeded (redirect to home or status 200 with session)
            if login_response.status_code == 200:
                # Check for session cookie or redirect
                if "session" in self.session.cookies or login_response.url != f"{self.base_url}/login.html":
                    self._authenticated = True
                    return True

            # Try alternative login endpoint
            alt_response = self.session.post(
                f"{self.base_url}/login.cgi",
                data=login_data,
                timeout=10
            )
            if alt_response.status_code == 200:
                self._authenticated = True
                return True

        except Exception as e:
            self._last_error = f"Authentication failed: {e}"

        self._authenticated = False
        return False

    def get_router_info(self) -> RouterInfo:
        """Get router identity and metadata."""
        info = RouterInfo(
            manufacturer="JioFiber",
            model="JIDU6601",
            data_source=DataSource.ROUTER_API,
        )

        try:
            # Try multiple endpoints for system info
            endpoints = [
                "/api/system/info",
                "/api/device/info",
                "/goform/get_sys_info",
                "/cgi-bin/luci/admin/status",
            ]

            for endpoint in endpoints:
                try:
                    r = self.session.get(f"{self.base_url}{endpoint}", timeout=5)
                    if r.status_code == 200:
                        self._parse_system_info(info, r.text, endpoint)
                        break
                except Exception:
                    continue

            # Try to get firmware version from main page
            if info.firmware_version == "":
                try:
                    r = self.session.get(self.base_url, timeout=5)
                    if r.status_code == 200:
                        self._extract_firmware(info, r.text)
                except Exception:
                    pass

        except Exception as e:
            self._last_error = f"Failed to get router info: {e}"
            info.raw_data["error"] = str(e)

        info.last_seen = __import__("datetime").datetime.now()
        return info

    def _parse_system_info(self, info: RouterInfo, content: str, endpoint: str) -> None:
        """Parse system info from various endpoints."""
        info.raw_data["endpoint"] = endpoint
        info.raw_data["content_length"] = len(content)

        # Try JSON first
        try:
            data = json.loads(content)
            if isinstance(data, dict):
                info.model = data.get("model", data.get("device_model", info.model))
                info.firmware_version = data.get("firmware", data.get("fw_version", data.get("version", info.firmware_version)))
                info.serial_number = data.get("serial", data.get("sn", info.serial_number))
                info.mac_address = data.get("mac", data.get("device_mac", info.mac_address))
                info.uptime_seconds = data.get("uptime", data.get("uptime_seconds", info.uptime_seconds))
                info.raw_data["json"] = data
                return
        except json.JSONDecodeError:
            pass

        # Try HTML parsing for stock firmware
        if "jio" in content.lower() or "jioc" in content.lower():
            info.manufacturer = "JioFiber"
            info.model = "JIDU6601"

            # Extract firmware from content
            self._extract_firmware(info, content)

            # Extract MAC from common patterns
            mac_match = re.search(r'([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})', content)
            if mac_match:
                info.mac_address = mac_match.group(0).upper()

    def _extract_firmware(self, info: RouterInfo, content: str) -> None:
        """Extract firmware version from HTML/JS content."""
        # Known JioFiber firmware pattern
        patterns = [
            r'SPEDJIO_JIDU6601_R[\d\.]+',
            r'firmware["\s:=]+([\w\.\-_]+)',
            r'fw_version["\s:=]+([\w\.\-_]+)',
            r'version["\s:=]+([\w\.\-_]+)',
            r'Firmware\s*[:\-]\s*([\w\.\-_]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                fw = match.group(1) if match.groups() else match.group(0)
                if fw and len(fw) > 2:
                    info.firmware_version = fw
                    break

    def get_connected_devices(self) -> list[ConnectedDevice]:
        """Get list of connected devices."""
        devices = []

        if not self._authenticated:
            self._last_error = "Not authenticated"
            return devices

        try:
            endpoints = [
                "/api/client/list",
                "/goform/get_client_list",
                "/cgi-bin/luci/admin/network/clients",
            ]

            for endpoint in endpoints:
                try:
                    r = self.session.get(f"{self.base_url}{endpoint}", timeout=5)
                    if r.status_code == 200:
                        devices = self._parse_client_list(r.text, endpoint)
                        if devices:
                            break
                except Exception:
                    continue

        except Exception as e:
            self._last_error = f"Failed to get connected devices: {e}"

        return devices

    def _parse_client_list(self, content: str, endpoint: str) -> list[ConnectedDevice]:
        """Parse client list from various endpoints."""
        devices = []

        try:
            data = json.loads(content)
            if isinstance(data, dict):
                clients = data.get("clients", data.get("device_list", data.get("list", [])))
            elif isinstance(data, list):
                clients = data
            else:
                clients = []
        except json.JSONDecodeError:
            # Try HTML table parsing
            clients = self._parse_html_table(content)

        for client in clients:
            if isinstance(client, dict):
                device = ConnectedDevice(
                    ip_address=client.get("ip", client.get("ipaddr", client.get("IP", ""))),
                    mac_address=client.get("mac", client.get("macaddr", client.get("MAC", ""))).upper(),
                    hostname=client.get("name", client.get("hostname", client.get("host", ""))),
                    connection_type=client.get("type", client.get("connection_type", client.get("interface", "unknown"))).lower(),
                    ssid=client.get("ssid", client.get("wifi_name", "")),
                    band=client.get("band", client.get("frequency", "")),
                    signal_strength=client.get("signal", client.get("rssi", client.get("strength", 0))),
                    rx_bytes=int(client.get("rx_bytes", client.get("rx", 0))),
                    tx_bytes=int(client.get("tx_bytes", client.get("tx", 0))),
                    data_source=DataSource.ROUTER_API,
                    raw_data=client,
                )
                if device.mac_address and device.ip_address:
                    devices.append(device)

        return devices

    def _parse_html_table(self, html: str) -> list[dict]:
        """Parse HTML table for client list (fallback)."""
        # Simple regex-based table parsing
        clients = []
        # Look for table rows with IP/MAC patterns
        row_pattern = r'<tr[^>]*>(.*?)</tr>'
        cell_pattern = r'<td[^>]*>(.*?)</td>'

        for row_match in re.finditer(row_pattern, html, re.DOTALL | re.IGNORECASE):
            row = row_match.group(1)
            cells = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(cell_pattern, row, re.DOTALL | re.IGNORECASE)]
            if len(cells) >= 2:
                # Heuristic: find IP and MAC in cells
                ip = ""
                mac = ""
                for cell in cells:
                    if re.match(r'\d+\.\d+\.\d+\.\d+', cell):
                        ip = cell
                    elif re.match(r'([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}', cell):
                        mac = cell.upper()
                if ip and mac:
                    clients.append({"ip": ip, "mac": mac})

        return clients

    def get_radio_info(self) -> list[RadioInfo]:
        """Get wireless radio information."""
        radios = []

        try:
            endpoints = [
                "/api/wlan/status",
                "/goform/get_wlan_info",
                "/cgi-bin/luci/admin/network/wireless",
            ]

            for endpoint in endpoints:
                try:
                    r = self.session.get(f"{self.base_url}{endpoint}", timeout=5)
                    if r.status_code == 200:
                        radios = self._parse_radio_info(r.text, endpoint)
                        if radios:
                            break
                except Exception:
                    continue

        except Exception as e:
            self._last_error = f"Failed to get radio info: {e}"

        return radios

    def _parse_radio_info(self, content: str, endpoint: str) -> list[RadioInfo]:
        """Parse radio info from various endpoints."""
        radios = []

        try:
            data = json.loads(content)
            radio_list = data.get("radios", data.get("wlan", data.get("wireless", [])))
            if isinstance(radio_list, dict):
                radio_list = [radio_list]
        except json.JSONDecodeError:
            radio_list = []

        for i, radio in enumerate(radio_list):
            if isinstance(radio, dict):
                radio_info = RadioInfo(
                    radio_id=radio.get("id", radio.get("radio_id", f"radio{i}")),
                    band=radio.get("band", radio.get("frequency", "")).replace("GHz", "GHz"),
                    enabled=radio.get("enabled", radio.get("status", "up") == "up"),
                    channel=int(radio.get("channel", radio.get("ch", 0))),
                    channel_width=radio.get("width", radio.get("bandwidth", radio.get("ht_mode", ""))),
                    tx_power=int(radio.get("txpower", radio.get("power", 0))),
                    ssid=radio.get("ssid", radio.get("essid", "")),
                    bssid=radio.get("bssid", radio.get("mac", "")).upper(),
                    encryption=radio.get("encryption", radio.get("security", "")),
                    connected_clients=int(radio.get("clients", radio.get("assoc", 0))),
                    channel_utilization=float(radio.get("utilization", radio.get("channel_util", 0.0))),
                    rx_bytes=int(radio.get("rx_bytes", radio.get("rx", 0))),
                    tx_bytes=int(radio.get("tx_bytes", radio.get("tx", 0))),
                    rx_errors=int(radio.get("rx_errors", radio.get("rx_err", 0))),
                    tx_errors=int(radio.get("tx_errors", radio.get("tx_err", 0))),
                    data_source=DataSource.ROUTER_API,
                    raw_data=radio,
                )
                radios.append(radio_info)

        return radios

    def test_connection(self) -> dict:
        """Test connection and return capability assessment."""
        result = {
            "reachable": False,
            "authenticated": False,
            "router_info": None,
            "connected_devices": 0,
            "radios": 0,
            "capabilities": {},
            "errors": [],
        }

        # Test reachability
        result["reachable"] = self.is_available()
        if not result["reachable"]:
            result["errors"].append("Router not reachable")
            return result

        # Test authentication
        result["authenticated"] = self.authenticate()
        if not result["authenticated"]:
            result["errors"].append("Authentication failed - provide valid credentials")
            # Still try to get basic info without auth
        else:
            result["capabilities"]["auth"] = "success"

        # Get router info
        try:
            info = self.get_router_info()
            result["router_info"] = {
                "manufacturer": info.manufacturer,
                "model": info.model,
                "firmware": info.firmware_version,
                "mac": info.mac_address,
                "uptime": info.uptime_seconds,
            }
        except Exception as e:
            result["errors"].append(f"Router info: {e}")

        # Get connected devices
        try:
            devices = self.get_connected_devices()
            result["connected_devices"] = len(devices)
            result["capabilities"]["connected_devices"] = True
        except Exception as e:
            result["errors"].append(f"Connected devices: {e}")

        # Get radio info
        try:
            radios = self.get_radio_info()
            result["radios"] = len(radios)
            result["capabilities"]["radio_info"] = True
        except Exception as e:
            result["errors"].append(f"Radio info: {e}")

        return result

    # ============================================================
    # REMEDIATION READINESS (DRY-RUN ONLY)
    # ============================================================

    def get_supported_actions(self) -> list[dict]:
        """
        Get list of supported remediation actions.

        These are DRY-RUN only - no actual changes are made.
        Actual execution requires explicit user approval via separate interface.
        """
        actions = []

        if not self._authenticated:
            return actions

        # Channel change (if supported by firmware API)
        actions.append({
            "action_id": "change_channel",
            "name": "Change Wi-Fi Channel",
            "description": "Change wireless channel to reduce interference",
            "target": "radio",
            "parameters": {
                "radio_id": {"type": "string", "description": "Radio identifier"},
                "channel": {"type": "integer", "description": "Target channel number"},
                "band": {"type": "string", "description": "Band (2.4GHz/5GHz)"},
            },
            "requires_confirmation": True,
            "rollback_possible": True,
            "risk_level": "LOW",
            "dry_run_only": True,  # Always true for stock firmware
        })

        # Channel width change
        actions.append({
            "action_id": "change_channel_width",
            "name": "Change Channel Width",
            "description": "Adjust channel bandwidth (20/40/80/160 MHz)",
            "target": "radio",
            "parameters": {
                "radio_id": {"type": "string"},
                "width": {"type": "string", "enum": ["20MHz", "40MHz", "80MHz", "160MHz"]},
            },
            "requires_confirmation": True,
            "rollback_possible": True,
            "risk_level": "MEDIUM",
            "dry_run_only": True,
        })

        # TX power adjustment
        actions.append({
            "action_id": "change_tx_power",
            "name": "Adjust TX Power",
            "description": "Change transmit power level",
            "target": "radio",
            "parameters": {
                "radio_id": {"type": "string"},
                "power_dbm": {"type": "integer", "minimum": 0, "maximum": 30},
            },
            "requires_confirmation": True,
            "rollback_possible": True,
            "risk_level": "MEDIUM",
            "dry_run_only": True,
        })

        # SSID change
        actions.append({
            "action_id": "change_ssid",
            "name": "Change SSID",
            "description": "Modify wireless network name",
            "target": "radio",
            "parameters": {
                "radio_id": {"type": "string"},
                "ssid": {"type": "string", "minLength": 1, "maxLength": 32},
            },
            "requires_confirmation": True,
            "rollback_possible": True,
            "risk_level": "HIGH",  # Disconnects all clients
            "dry_run_only": True,
        })

        # Radio enable/disable
        actions.append({
            "action_id": "toggle_radio",
            "name": "Enable/Disable Radio",
            "description": "Turn wireless radio on or off",
            "target": "radio",
            "parameters": {
                "radio_id": {"type": "string"},
                "enabled": {"type": "boolean"},
            },
            "requires_confirmation": True,
            "rollback_possible": True,
            "risk_level": "HIGH",  # Disconnects all clients
            "dry_run_only": True,
        })

        return actions

    def dry_run_action(self, action_id: str, parameters: dict) -> dict:
        """
        Perform dry-run of a remediation action.

        Returns prediction of what would happen without making changes.
        """
        result = {
            "action_id": action_id,
            "parameters": parameters,
            "dry_run": True,
            "predicted_outcome": {},
            "warnings": [],
            "requires_approval": True,
        }

        if not self._authenticated:
            result["warnings"].append("Not authenticated")
            return result

        # Validate action
        supported = {a["action_id"]: a for a in self.get_supported_actions()}
        if action_id not in supported:
            result["warnings"].append(f"Unsupported action: {action_id}")
            return result

        action = supported[action_id]
        result["requires_approval"] = action["requires_confirmation"]
        result["risk_level"] = action["risk_level"]

        # Simulate outcome based on action type
        if action_id == "change_channel":
            channel = parameters.get("channel")
            band = parameters.get("band")
            result["predicted_outcome"] = {
                "description": f"Would change {band} radio to channel {channel}",
                "affected_clients": "All clients on this radio would reconnect",
                "downtime_estimate_seconds": 5,
            }
            if channel in [1, 6, 11] and band == "2.4GHz":
                result["warnings"].append("Channel 1/6/11 are standard non-overlapping channels")
            elif channel not in [1, 6, 11] and band == "2.4GHz":
                result["warnings"].append("Non-standard 2.4GHz channel may cause interference")

        elif action_id == "change_channel_width":
            width = parameters.get("width")
            result["predicted_outcome"] = {
                "description": f"Would change channel width to {width}",
                "affected_clients": "All clients on this radio would reconnect",
                "downtime_estimate_seconds": 10,
                "throughput_impact": "Wider channels = higher peak throughput, more interference",
            }
            if width == "160MHz":
                result["warnings"].append("160MHz requires DFS channels and compatible clients")

        elif action_id == "change_tx_power":
            power = parameters.get("power_dbm")
            result["predicted_outcome"] = {
                "description": f"Would set TX power to {power} dBm",
                "affected_clients": "May affect range and client connectivity at edges",
            }
            if power > 20:
                result["warnings"].append("High TX power may cause interference with neighbors")
            elif power < 10:
                result["warnings"].append("Low TX power may reduce coverage area")

        elif action_id == "change_ssid":
            ssid = parameters.get("ssid")
            result["predicted_outcome"] = {
                "description": f"Would change SSID to '{ssid}'",
                "affected_clients": "ALL clients would disconnect and need to reconnect",
                "downtime_estimate_seconds": 30,
                "client_impact": "Requires manual reconnection on all devices",
            }
            result["warnings"].append("HIGH IMPACT: All wireless clients will disconnect")

        elif action_id == "toggle_radio":
            enabled = parameters.get("enabled")
            result["predicted_outcome"] = {
                "description": f"Would {'enable' if enabled else 'disable'} radio",
                "affected_clients": f"All clients on this radio would {'connect' if enabled else 'disconnect'}",
                "downtime_estimate_seconds": 5 if enabled else 0,
            }
            if not enabled:
                result["warnings"].append("HIGH IMPACT: Radio will be disabled, all wireless clients disconnected")

        return result

    def execute_action(self, action_id: str, parameters: dict, confirm: bool = False) -> dict:
        """
        Execute a remediation action.

        REQUIRES explicit confirm=True. Dry-run is default.

        Note: Stock firmware does not expose write APIs, so this is a stub
        for future OpenWrt/custom firmware support.
        """
        result = {
            "action_id": action_id,
            "parameters": parameters,
            "executed": False,
            "success": False,
            "message": "",
        }

        if not confirm:
            result["message"] = "Action not executed: explicit confirmation required (confirm=True)"
            result["dry_run"] = self.dry_run_action(action_id, parameters)
            return result

        if not self._authenticated:
            result["message"] = "Not authenticated"
            return result

        # Check if action is supported
        supported = {a["action_id"]: a for a in self.get_supported_actions()}
        if action_id not in supported:
            result["message"] = f"Unsupported action: {action_id}"
            return result

        # Stock firmware doesn't expose write APIs
        result["message"] = "Write operations not supported on stock JioFiber firmware"
        result["dry_run"] = self.dry_run_action(action_id, parameters)
        result["note"] = "Requires custom firmware (OpenWrt) or vendor API for actual execution"

        return result