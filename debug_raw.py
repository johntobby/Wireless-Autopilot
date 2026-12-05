import sys
sys.path.insert(0, '.')
import ctypes
from app.telemetry.windows_wifi import create_collector, GUID, WlanQueryInterface, WlanFreeMemory

collector = create_collector()
with collector:
    interfaces = collector.get_interfaces()
    connected = collector.get_connected_interface()
    iface_guid_str = connected['guid']
    iface_guid = GUID()
    parts = iface_guid_str.strip('{}').split('-')
    iface_guid.Data1 = int(parts[0], 16)
    iface_guid.Data2 = int(parts[1], 16)
    iface_guid.Data3 = int(parts[2], 16)
    d4 = bytes.fromhex(parts[3] + parts[4])
    for i, b in enumerate(bytes.fromhex(parts[3] + parts[4])):
        iface_guid.Data4[i] = b

    from app.telemetry.windows_wifi import wlanapi, WlanQueryInterface, WlanFreeMemory
    data_size = ctypes.wintypes.DWORD()
    data_ptr = ctypes.c_void_p()

    result = WlanQueryInterface(
        collector._handle,
        ctypes.byref(iface_guid),
        ctypes.c_int(7),
        None,
        ctypes.byref(data_size),
        ctypes.byref(data_ptr),
        None,
    )

    raw_bytes = ctypes.string_at(data_ptr, data_size.value)
    WlanFreeMemory(data_ptr)

    # Print raw bytes around offset 520 (pointers) and 536 (dot11Ssid)
    print('Offset 516-550:')
    for i in range(516, 550, 8):
        chunk = raw_bytes[i:i+8]
        if len(chunk) == 8:
            val = int.from_bytes(chunk, 'little')
            print(f'  Offset {i:3d}: 0x{val:016x}')

    print()
    print('Offset 536-560 (DOT11_SSID + bssType):')
    for i in range(536, 560, 4):
        chunk = raw_bytes[i:i+4]
        if len(chunk) == 4:
            val = int.from_bytes(chunk, 'little')
            print(f'  Offset {i:3d}: 0x{val:08x} ({val})')