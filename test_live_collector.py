#!/usr/bin/env python
"""Test the live Windows Wi-Fi collector."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.telemetry.windows_wifi import create_collector

def main():
    print("Testing Windows Wi-Fi Collector...")
    print("=" * 60)

    collector = create_collector()
    if not collector:
        print("Not on Windows or collector unavailable")
        return False

    print("Collector created successfully")

    with collector:
        interfaces = collector.get_interfaces()
        print(f"\nFound {len(interfaces)} interfaces:")
        for iface in interfaces:
            print(f"  GUID: {iface['guid']}")
            print(f"  Description: {iface['description']}")
            print(f"  State: {iface['state']}")

        connected = collector.get_connected_interface()
        if connected:
            print(f"\nConnected interface: {connected['description']} ({connected['guid']})")
            snapshot = collector.collect_snapshot(include_probes=True)
            print(f"\nStatus: {snapshot.connection_status}")
            print(f"Interface: {snapshot.interface_name}")
            print(f"SSID: {snapshot.ssid.value if snapshot.ssid.is_available() else 'UNAVAILABLE'}")
            print(f"Signal Quality: {snapshot.signal_quality_pct.value if snapshot.signal_quality_pct.is_available() else 'UNAVAILABLE'}%")
            print(f"RSSI: {snapshot.rssi_dbm.value if snapshot.rssi_dbm.is_available() else 'UNAVAILABLE'} dBm")
            print(f"Channel: {snapshot.channel.value if snapshot.channel.is_available() else 'UNAVAILABLE'}")
            print(f"PHY: {snapshot.phy_type.value if snapshot.phy_type.is_available() else 'UNAVAILABLE'}")
            print(f"RX Rate: {snapshot.rx_link_rate_mbps.value if snapshot.rx_link_rate_mbps.is_available() else 'UNAVAILABLE'} Mbps")
            print(f"TX Rate: {snapshot.tx_link_rate_mbps.value if snapshot.tx_link_rate_mbps.is_available() else 'UNAVAILABLE'} Mbps")

            if snapshot.gateway_probe:
                print(f"Gateway Probe: {snapshot.gateway_probe.avg_latency_ms}ms avg, {snapshot.gateway_probe.packet_loss_pct}% loss")
            else:
                print("Gateway Probe: UNAVAILABLE")

            if snapshot.external_probe:
                print(f"External Probe: {snapshot.external_probe.avg_latency_ms}ms avg, {snapshot.external_probe.packet_loss_pct}% loss")
            else:
                print("External Probe: UNAVAILABLE")

            print(f"Warnings: {snapshot.warnings}")
            print(f"Collection duration: {snapshot.collection_duration_ms:.1f}ms")
        else:
            print("\nNo connected interface found")

    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)