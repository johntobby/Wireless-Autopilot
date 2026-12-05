"""Router discovery and identification."""

from __future__ import annotations

import requests
import socket
import subprocess
from typing import Optional

from app.integrations.routers.base import DataSource
from app.integrations.routers.jiofiber import JioFiberAdapter


def identify_router_model(gateway: str, timeout: int = 5) -> dict:
    """
    Attempt to identify router model from gateway.

    Returns dict with:
    - manufacturer
    - model
    - firmware
    - confidence (0-100)
    - method used
    """
    result = {
        "manufacturer": "Unknown",
        "model": "Unknown",
        "firmware": "Unknown",
        "confidence": 0,
        "method": "none",
    }

    # Try HTTP fingerprinting
    http_result = _fingerprint_http(gateway, timeout)
    if http_result["confidence"] > result["confidence"]:
        result = http_result

    # Try UPnP
    upnp_result = _fingerprint_upnp(gateway, timeout)
    if upnp_result["confidence"] > result["confidence"]:
        result = upnp_result

    # Try SNMP
    snmp_result = _fingerprint_snmp(gateway, timeout)
    if snmp_result["confidence"] > result["confidence"]:
        result = snmp_result

    return result


def _fingerprint_http(gateway: str, timeout: int) -> dict:
    """Fingerprint router via HTTP."""
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    result = {"manufacturer": "Unknown", "model": "Unknown", "firmware": "Unknown", "confidence": 0, "method": "http"}

    try:
        # Try root first to detect SPA
        r = requests.get(f"http://{gateway}", timeout=timeout, verify=False)
        if r.status_code == 200:
            content = r.text.lower()

            # JioFiber SPA detection
            if "jio" in content or "jioc" in content or "jidu6601" in content or "jio application" in content:
                result["manufacturer"] = "JioFiber"
                result["model"] = "JIDU6601"
                result["confidence"] = 85
                result["method"] = "http:spa_detected"

            # Generic detection patterns
            if "openwrt" in content:
                result["manufacturer"] = "OpenWrt"
                result["confidence"] = max(result["confidence"], 70)

            # Extract firmware from common patterns
            import re
            fw_patterns = [
                r'firmware["\s:]+([\w\.\-_]+)',
                r'version["\s:]+([\w\.\-_]+)',
                r'fwver["\s:]+([\w\.\-_]+)',
            ]
            for pattern in fw_patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    result["firmware"] = match.group(1)
                    break

        # Try common API paths
        paths = [
            ("/api/system/info", "api_system_info"),
            ("/api/device/info", "api_device_info"),
            ("/goform/get_sys_info", "goform_sys_info"),
            ("/cgi-bin/luci", "luci"),
            ("/status", "status"),
        ]

        for path, method in paths:
            try:
                r = requests.get(f"http://{gateway}{path}", timeout=timeout, verify=False)
                if r.status_code == 200:
                    content = r.text.lower()
                    if "jio" in content or "jioc" in content:
                        result["manufacturer"] = "JioFiber"
                        result["model"] = "JIDU6601"
                        result["confidence"] = max(result["confidence"], 90)
                        result["method"] = f"http:{method}"
            except Exception:
                continue

    except Exception:
        pass

    return result


def _fingerprint_upnp(gateway: str, timeout: int) -> dict:
    """Fingerprint router via UPnP."""
    result = {"manufacturer": "Unknown", "model": "Unknown", "firmware": "Unknown", "confidence": 0, "method": "upnp"}

    try:
        import upnpy
        upnp = upnpy.UPnP()
        upnp.discover()

        for device in upnp.devices:
            manufacturer = getattr(device, "manufacturer", "").lower()
            model = getattr(device, "model_name", "").lower()

            if "jio" in manufacturer or "jio" in model:
                result["manufacturer"] = "JioFiber"
                result["model"] = "JIDU6601"
                result["confidence"] = 90
                result["method"] = "upnp"
                break

    except ImportError:
        pass
    except Exception:
        pass

    return result


def _fingerprint_snmp(gateway: str, timeout: int) -> dict:
    """Fingerprint router via SNMP."""
    result = {"manufacturer": "Unknown", "model": "Unknown", "firmware": "Unknown", "confidence": 0, "method": "snmp"}

    try:
        # Try common community strings
        communities = ["public", "private", "jio", "jiofiber"]

        for community in communities:
            try:
                cmd = ["snmpwalk", "-v2c", "-c", community, gateway, "1.3.6.1.2.1.1"]
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
                if proc.returncode == 0:
                    output = proc.stdout.lower()
                    if "jio" in output or "jioc" in output:
                        result["manufacturer"] = "JioFiber"
                        result["model"] = "JIDU6601"
                        result["confidence"] = 85
                        result["method"] = f"snmp:{community}"
                    # Parse sysDescr for firmware
                    for line in proc.stdout.splitlines():
                        if "sysdescr" in line.lower():
                            result["firmware"] = line.split("=")[-1].strip()
                    break
            except Exception:
                continue

    except FileNotFoundError:
        pass
    except Exception:
        pass

    return result


def discover_router(gateway: str = None, username: str = "", password: str = "") -> Optional[object]:
    """
    Discover and return appropriate router adapter.

    Args:
        gateway: Router IP address (auto-detected if None)
        username: Admin username
        password: Admin password

    Returns:
        RouterAdapter instance or None if unsupported
    """
    if gateway is None:
        # Auto-detect default gateway
        gateway = _get_default_gateway()

    if not gateway:
        return None

    # Identify router
    info = identify_router_model(gateway)

    # Try to instantiate matching adapter
    if info["manufacturer"] == "JioFiber":
        return JioFiberAdapter(gateway, username, password)

    # Add more manufacturers here as needed

    return None


def _get_default_gateway() -> Optional[str]:
    """Get default gateway IP."""
    try:
        import subprocess
        result = subprocess.run(
            ["route", "print", "0.0.0.0"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                if line.strip().startswith("0.0.0.0"):
                    parts = line.split()
                    if len(parts) >= 3:
                        return parts[2]
    except Exception:
        pass
    return None