import requests
import urllib3
urllib3.disable_warnings()

gateway = "192.168.31.1"
print(f"Probing {gateway}...")

# Try HTTP
try:
    r = requests.get(f"http://{gateway}", timeout=5)
    print(f"HTTP: {r.status_code}, {len(r.text)} bytes")
    if r.status_code == 200:
        print(r.text[:2000])
except Exception as e:
    print(f"HTTP error: {e}")

# Try HTTPS
try:
    r = requests.get(f"https://{gateway}", timeout=5, verify=False)
    print(f"HTTPS: {r.status_code}, {len(r.text)} bytes")
except Exception as e:
    print(f"HTTPS error: {e}")