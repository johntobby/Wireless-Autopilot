#!/usr/bin/env python3
"""Probe JioFiber router for available interfaces."""

import requests
import json
import socket
import subprocess
import sys

GATEWAY = "192.168.31.1"

def probe_http():
    """Probe HTTP interface."""
    print(f"=== Probing HTTP on {GATEWAY} ===")
    try:
        r = requests.get(f"http://{GATEWAY}", timeout=5)
        print(f"Status: {r.status_code}")
        print(f"Headers: {dict(r.headers)}")
        print(f"Content length: {len(r.text)}")
        print(f"First 1000 chars:\n{r.text[:1000]}")
    except Exception as e:
        print(f"HTTP Error: {e}")

def probe_https():
    """Probe HTTPS interface."""
    print(f"\n=== Probing HTTPS on {GATEWAY} ===")
    try:
        r = requests.get(f"https://{GATEWAY}", timeout=5, verify=False)
        print(f"Status: {r.status_code}")
        print(f"Content length: {len(r.text)}")
        print(f"First 1000 chars:\n{r.text[:1000]}")
    except Exception as e:
        print(f"HTTPS Error: {e}")

def probe_common_paths():
    """Probe common router API paths."""
    paths = [
        "/api",
        "/api/status",
        "/api/device/info",
        "/api/system/info",
        "/api/wlan/status",
        "/api/client/list",
        "/cgi-bin/luci",
        "/ubus",
        "/jsonrpc",
        "/goform/get_sys_info",
        "/goform/get_wlan_info",
        "/jio",
        "/jiofiber",
        "/status",
        "/info",
        "/system",
        "/wlan",
        "/client",
    ]

    print(f"\n=== Probing common paths on {GATEWAY} ===")
    for path in paths:
        try:
            r = requests.get(f"http://{GATEWAY}{path}", timeout=3)
            if r.status_code < 400:
                print(f"  FOUND: {path} -> {r.status_code} ({len(r.text)} bytes)")
                print(f"    First 200: {r.text[:200]}")
            else:
                print(f"  {path} -> {r.status_code}")
        except Exception as e:
            print(f"  {path} -> Error: {e}")

def check_snmp():
    """Check SNMP."""
    print(f"\n=== Checking SNMP on {GATEWAY} ===")
    try:
        result = subprocess.run(
            ["snmpwalk", "-v2c", "-c", "public", GATEWAY, "1.3.6.1.2.1.1"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            print("SNMP public community works!")
            print(result.stdout[:1000])
        else:
            print(f"SNMP failed: {result.stderr}")
    except FileNotFoundError:
        print("snmpwalk not installed")
    except Exception as e:
        print(f"SNMP error: {e}")

def check_upnp():
    """Check UPnP."""
    print(f"\n=== Checking UPnP on {GATEWAY} ===")
    try:
        import upnpy
        upnp = upnpy.UPnP()
        upnp.discover()
        print("UPnP devices found:")
        for device in upnp.devices:
            print(f"  {device}")
    except ImportError:
        print("upnpy not installed")
    except Exception as e:
        print(f"UPnP error: {e}")

def check_mdns():
    """Check mDNS."""
    print(f"\n=== Checking mDNS ===")
    try:
        import zeroconf
        zc = zeroconf.Zeroconf()
        browser = zeroconf.ServiceBrowser(zc, "_http._tcp.local.", handlers=[])
        print("mDNS browsing started (check logs)")
    except ImportError:
        print("zeroconf not installed")
    except Exception as e:
        print(f"mDNS error: {e}")

def check_telnet_ssh():
    """Check telnet/SSH ports."""
    print(f"\n=== Checking common management ports ===")
    ports = [22, 23, 80, 443, 8080, 8443, 1900, 5353]
    for port in ports:
        try:
            sock = socket.create_connection((GATEWAY, port), timeout=2)
            sock.close()
            print(f"  Port {port}: OPEN")
        except:
            print(f"  Port {port}: closed/filtered")

if __name__ == "__main__":
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    check_telnet_ssh()
    probe_http()
    probe_https()
    probe_common_paths()
    check_snmp()
    check_upnp()
    check_mdns()

    print("\n=== Discovery complete ===")