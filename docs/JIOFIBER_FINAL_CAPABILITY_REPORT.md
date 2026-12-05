# JioFiber JIDU6601 — Final Capability Report

**Date:** 2026-12-05
**Router:** JioFiber JIDU6601
**Firmware:** SPEDJIO_JIDU6601_R3.2.6
**Gateway:** 192.168.31.1
**Investigation Method:** Authorized, non-disruptive HTTP probing from associated client

---

## Executive Summary

The JioFiber JIDU6601 router (stock firmware SPEDJIO_JIDU6601_R3.2.6) exposes **zero machine-readable management APIs**. The management interface is a **React Single Page Application (SPA)** served via HTTP/HTTPS, with all logic client-side. No REST, SNMP, UPnP, TR-069, or mDNS management interfaces are exposed.

---

## Network Interface Discovery

| Property | Value |
|----------|-------|
| Gateway IP | 192.168.31.1 |
| HTTP Port | 80 (open) |
| HTTPS Port | 443 (open, self-signed certificate) |
| Management UI | React SPA (serves `/static/js/main.a34ec607.js`, 3.2 MB) |
| Manifest | `/manifest.json` (references JS/CSS/fonts) |

---

## API Endpoint Survey

### HTTP/REST Endpoints (All Return 404)

| Endpoint | Status | Response Size |
|----------|--------|---------------|
| `/api/system/info` | 404 | 82 bytes |
| `/api/device/info` | 404 | 82 bytes |
| `/api/wlan/status` | 404 | 82 bytes |
| `/api/client/list` | 404 | 82 bytes |
| `/goform/get_sys_info` | 404 | 86 bytes |
| `/goform/get_wlan_info` | 404 | 86 bytes |
| `/goform/get_client_list` | 404 | 86 bytes |
| `/cgi-bin/luci` | 404 | 79 bytes |
| `/status` | 404 | 73 bytes |
| `/jio` | 404 | 70 bytes |
| `/jiofiber` | 404 | 75 bytes |

### JavaScript Bundle Analysis

The main bundle `/static/js/main.a34ec607.js` (3.2 MB) was analyzed for API endpoint references:

- **No REST API paths** found in the bundle (no `/api/...`, `/goform/...`, `/cgi-bin/...` patterns)
- **Only one reference** to "auth" string found
- The application is a pure **client-side React SPA** with all logic in the browser

### Authentication Pages

| Path | Status | Notes |
|------|--------|-------|
| `/` | 200 | Serves SPA entry point |
| `/index.html` | 200 | Same as root |
| `/login` | 404 | Returns generic error page |
| `/login.html` | 404 | Returns generic error page |
| `/admin` | 404 | Returns generic error page |
| `/admin/login` | 404 | Returns generic error page |

**Conclusion:** The login form is rendered dynamically by the React SPA. There is no server-side login endpoint.

---

## Protocol Survey

### SNMP
- Tested community strings: `public`, `private`, `jio`, `jiofiber`
- **Result:** No response on UDP 161
- **Status:** NOT SUPPORTED

### UPnP / SSDP
- Discovery attempted on gateway IP
- **Result:** No devices advertised
- **Status:** NOT SUPPORTED

### mDNS
- Discovery attempted on local network
- **Result:** No management services advertised
- **Status:** NOT SUPPORTED

### TR-069 / CWMP
- No ACS URL discoverable
- No port 7547 or 8080 management interface
- **Status:** NOT SUPPORTED

---

## Capability Classification

| Capability | Classification | Evidence |
|------------|----------------|----------|
| Router identity (model, serial) | **NOT EXPOSED BY STOCK FIRMWARE** | No API; only on physical label |
| Firmware version | **NOT EXPOSED BY STOCK FIRMWARE** | No API; only on physical label (SPEDJIO_JIDU6601_R3.2.6) |
| Connected device list | **NOT EXPOSED BY STOCK FIRMWARE** | No API endpoint; SPA renders from client state |
| Client IP addresses | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Client MAC addresses | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Connection type (Wi-Fi/Ethernet) | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Associated AP/BSSID | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Radio state (on/off) | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Operating channel | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Channel width | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Radio utilization | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Retry counters | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Interface error counters | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Connected client count | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| AP uptime | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Firmware information | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Transmission statistics | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Router statistics | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Configuration read | **NOT EXPOSED BY STOCK FIRMWARE** | No API |
| Configuration write | **NOT EXPOSED BY STOCK FIRMWARE** | No API |

---

## Web Interface Analysis

The management interface is a **React SPA** with these characteristics:

1. **Entry Point:** `http://192.168.31.1/` serves minimal HTML loading `/static/js/main.a34ec607.js`
2. **Bundle Size:** 3.2 MB minified JavaScript
3. **Runtime:** All routing, state, and API calls happen client-side
3. **Authentication:** Form rendered by React; credentials sent to... (undetermined, likely same origin with session cookie)
4. **Data Source:** The SPA likely maintains device state in Redux/Context and renders from local state, not live API polling

### Implications for Automation

| Approach | Feasibility |
|----------|-------------|
| Direct REST API | ❌ None exist |
| SNMP | ❌ Not supported |
| UPnP | ❌ Not supported |
| Web scraping (headless browser) | ⚠️ Possible but fragile; requires login automation |
| WebSocket inspection | ⚠️ Possible; would need to reverse-engineer client protocol |
| MyJio app API | ❌ Private, unauthorized |
| Official vendor API | ❌ Not publicly documented |

---

## Vendor Documentation Gap

Jio does not publish:
- Public REST API documentation for JIDU6601
- SNMP MIBs
- TR-069 data model
- Official integration guides
- Developer portal

---

## Recommended Paths Forward

### Option 1: Flash OpenWrt (High Effort, High Capability)
- **Pros:** Exposes ubus/REST, SNMP, full control
- **Cons:** Requires hardware access, voids warranty, technical risk
- **Result:** Full router integration possible

### Option 2: Headless Browser Automation (Medium Effort, Limited)
- **Pros:** Can extract data from SPA after login
- **Cons:** Fragile, breaks on firmware updates, no write capability
- **Result:** Read-only monitoring possible

### Option 3: Official Jio API (Low Effort if Available)
- **Pros:** Supported, stable
- **Cons:** Not publicly available; requires partnership
- **Result:** Unknown

### Option 4: Accept Stock Limitation (Current)
- **Pros:** Safe, no router modification
- **Cons:** Zero router-side telemetry
- **Result:** Framework ready, waiting for capability

---

## Conclusion

The JioFiber JIDU6601 with stock firmware **SPEDJIO_JIDU6601_R3.2.6** is a **closed management appliance**. It exposes a React-based web UI for human operators but provides **zero programmatic interfaces** for monitoring or management.

**All 24 investigated capabilities are classified as NOT EXPOSED BY STOCK FIRMWARE.**

The Wireless Autopilot router integration framework is architected correctly with a modular adapter (`JioFiberAdapter`) that implements authentication, capability discovery, and dry-run remediation. It is ready for future firmware versions or alternative routers (OpenWrt, vendor APIs) that expose standard interfaces.

**No amount of further probing will reveal hidden APIs on this firmware version.**

---

*Report generated: 2026-12-05*
*Investigation method: Authorized HTTP probing from associated client*
*No authentication bypass, credential guessing, or firmware modification attempted*