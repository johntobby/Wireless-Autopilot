"""Tests for router integration."""

from __future__ import annotations

import pytest
from unittest.mock import Mock, patch, MagicMock

from app.integrations.routers.base import (
    RouterAdapter,
    RouterInfo,
    ConnectedDevice,
    RadioInfo,
    RouterCapabilities,
    DataSource,
)
from app.integrations.routers.jiofiber import JioFiberAdapter
from app.integrations.routers.registry import RouterRegistry


class TestRouterBase:
    """Tests for base router classes."""

    def test_router_info_creation(self):
        info = RouterInfo(manufacturer="Test", model="Model1", firmware_version="1.0")
        assert info.manufacturer == "Test"
        assert info.model == "Model1"
        assert info.firmware_version == "1.0"

    def test_connected_device_creation(self):
        device = ConnectedDevice(
            ip_address="192.168.1.100",
            mac_address="AA:BB:CC:DD:EE:FF",
            hostname="test-device",
        )
        assert device.ip_address == "192.168.1.100"
        assert device.mac_address == "AA:BB:CC:DD:EE:FF"

    def test_connected_device_mac_redaction(self):
        device = ConnectedDevice(mac_address="AA:BB:CC:DD:EE:FF")
        safe = device.to_safe_dict(redact_mac=True)
        assert safe["mac_address"] == "AA:BB:CC:XX:XX:XX"

        safe_full = device.to_safe_dict(redact_mac=False)
        assert safe_full["mac_address"] == "AA:BB:CC:DD:EE:FF"

    def test_radio_info_creation(self):
        radio = RadioInfo(
            radio_id="radio0",
            band="5GHz",
            enabled=True,
            channel=157,
            channel_width="80MHz",
        )
        assert radio.band == "5GHz"
        assert radio.channel == 157

    def test_router_capabilities(self):
        caps = RouterCapabilities(
            get_router_info=True,
            get_connected_devices=True,
            get_radio_info=True,
        )
        assert caps.get_router_info is True
        assert caps.get_connected_devices is True


class TestJioFiberAdapter:
    """Tests for JioFiber adapter."""

    def test_manufacturer(self):
        adapter = JioFiberAdapter("192.168.1.1")
        assert adapter.manufacturer == "JioFiber"

    def test_supported_models(self):
        adapter = JioFiberAdapter("192.168.1.1")
        assert "JIDU6601" in adapter.supported_models

    def test_capabilities(self):
        adapter = JioFiberAdapter("192.168.1.1")
        caps = adapter.capabilities
        assert caps.get_router_info is True
        assert caps.get_connected_devices is True
        assert caps.get_radio_info is True
        assert caps.supports_auth is True
        assert caps.auth_type == "form"

    @patch("app.integrations.routers.jiofiber.requests.Session")
    def test_authenticate_success(self, mock_session_class):
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        # Mock login page response
        login_page = Mock()
        login_page.status_code = 200
        login_page.text = '<input name="csrf_token" value="test-token">'

        # Mock login response
        login_response = Mock()
        login_response.status_code = 200
        login_response.url = "http://192.168.31.1/home.html"

        mock_session.get.return_value = login_page
        mock_session.post.return_value = login_response
        mock_session.cookies = {"session": "abc123"}

        adapter = JioFiberAdapter("192.168.31.1", "admin", "password")
        adapter.session = mock_session

        result = adapter.authenticate()
        assert result is True
        assert adapter._authenticated is True

    @patch("app.integrations.routers.jiofiber.requests.Session")
    def test_authenticate_failure(self, mock_session_class):
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        login_page = Mock()
        login_page.status_code = 200
        login_page.text = ""

        login_response = Mock()
        login_response.status_code = 401

        mock_session.get.return_value = login_page
        mock_session.post.return_value = login_response
        mock_session.cookies = {}

        adapter = JioFiberAdapter("192.168.31.1", "admin", "wrong")
        adapter.session = mock_session

        result = adapter.authenticate()
        assert result is False
        assert adapter._authenticated is False

    def test_parse_system_info_json(self):
        adapter = JioFiberAdapter("192.168.31.1")
        info = RouterInfo()

        json_content = json.dumps({
            "model": "JIDU6601",
            "firmware": "SPEDJIO_JIDU6601_R3.2.6",
            "serial": "SN123456",
            "mac": "AA:BB:CC:DD:EE:FF",
            "uptime": 86400,
        })

        adapter._parse_system_info(info, json_content, "/api/system/info")

        assert info.model == "JIDU6601"
        assert info.firmware_version == "SPEDJIO_JIDU6601_R3.2.6"
        assert info.serial_number == "SN123456"
        assert info.mac_address == "AA:BB:CC:DD:EE:FF"
        assert info.uptime_seconds == 86400

    def test_extract_firmware_jio_pattern(self):
        adapter = JioFiberAdapter("192.168.31.1")
        info = RouterInfo()

        content = "var firmware = 'SPEDJIO_JIDU6601_R3.2.6';"
        adapter._extract_firmware(info, content)

        assert info.firmware_version == "SPEDJIO_JIDU6601_R3.2.6"

    def test_parse_client_list_json(self):
        adapter = JioFiberAdapter("192.168.31.1")

        json_content = json.dumps({
            "clients": [
                {
                    "ip": "192.168.31.10",
                    "mac": "aa:bb:cc:dd:ee:ff",
                    "name": "laptop",
                    "type": "wireless",
                    "ssid": "JioFiber-5G",
                    "band": "5GHz",
                    "signal": -65,
                    "rx_bytes": 1000000,
                    "tx_bytes": 500000,
                },
                {
                    "ip": "192.168.31.11",
                    "mac": "11:22:33:44:55:66",
                    "name": "phone",
                    "type": "wireless",
                    "ssid": "JioFiber-2G",
                    "band": "2.4GHz",
                    "signal": -72,
                    "rx_bytes": 500000,
                    "tx_bytes": 200000,
                }
            ]
        })

        devices = adapter._parse_client_list(json_content, "/api/client/list")

        assert len(devices) == 2
        assert devices[0].ip_address == "192.168.31.10"
        assert devices[0].mac_address == "AA:BB:CC:DD:EE:FF"
        assert devices[0].hostname == "laptop"
        assert devices[0].connection_type == "wireless"
        assert devices[0].ssid == "JioFiber-5G"
        assert devices[0].band == "5GHz"
        assert devices[0].signal_strength == -65
        assert devices[0].rx_bytes == 1000000
        assert devices[1].band == "2.4GHz"

    def test_parse_radio_info_json(self):
        adapter = JioFiberAdapter("192.168.31.1")

        json_content = json.dumps({
            "radios": [
                {
                    "id": "radio0",
                    "band": "5GHz",
                    "enabled": True,
                    "channel": 157,
                    "width": "80MHz",
                    "txpower": 20,
                    "ssid": "JioFiber-5G",
                    "bssid": "AA:BB:CC:DD:EE:00",
                    "encryption": "WPA2-PSK",
                    "clients": 5,
                    "utilization": 45.5,
                    "rx_bytes": 10000000,
                    "tx_bytes": 5000000,
                    "rx_errors": 10,
                    "tx_errors": 5,
                },
                {
                    "id": "radio1",
                    "band": "2.4GHz",
                    "enabled": True,
                    "channel": 6,
                    "width": "40MHz",
                    "txpower": 20,
                    "ssid": "JioFiber-2G",
                    "bssid": "AA:BB:CC:DD:EE:01",
                    "encryption": "WPA2-PSK",
                    "clients": 3,
                    "utilization": 30.0,
                    "rx_bytes": 5000000,
                    "tx_bytes": 2000000,
                    "rx_errors": 5,
                    "tx_errors": 2,
                }
            ]
        })

        radios = adapter._parse_radio_info(json_content, "/api/wlan/status")

        assert len(radios) == 2
        assert radios[0].radio_id == "radio0"
        assert radios[0].band == "5GHz"
        assert radios[0].enabled is True
        assert radios[0].channel == 157
        assert radios[0].channel_width == "80MHz"
        assert radios[0].tx_power == 20
        assert radios[0].ssid == "JioFiber-5G"
        assert radios[0].bssid == "AA:BB:CC:DD:EE:00"
        assert radios[0].connected_clients == 5
        assert radios[0].channel_utilization == 45.5
        assert radios[1].band == "2.4GHz"
        assert radios[1].channel == 6


class TestRouterRegistry:
    """Tests for router registry."""

    def test_register_and_get(self):
        class TestAdapter(RouterAdapter):
            @property
            def manufacturer(self):
                return "Test"

            @property
            def supported_models(self):
                return ["TestModel"]

            @property
            def capabilities(self):
                return RouterCapabilities()

            def authenticate(self):
                return True

            def get_router_info(self):
                return RouterInfo()

            def get_connected_devices(self):
                return []

            def get_radio_info(self):
                return []

        RouterRegistry.register("test", TestAdapter)
        adapter_class = RouterRegistry.get("test")
        assert adapter_class == TestAdapter

        adapter = RouterRegistry.create("test", "192.168.1.1")
        assert isinstance(adapter, TestAdapter)

        # Cleanup
        RouterRegistry._adapters.pop("test", None)

    def test_list_manufacturers(self):
        manufacturers = RouterRegistry.list_manufacturers()
        assert "jiofiber" in manufacturers


# Import json for tests
import json

if __name__ == "__main__":
    pytest.main([__file__, "-v"])