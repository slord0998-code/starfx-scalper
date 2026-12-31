import os, json, urllib.request
token = os.environ["DERIV_TOKEN"].strip()
req = urllib.request.Request(
    "https://api.derivws.com/trading/v1/options/accounts/DOT94741755/otp",
    data=b"{}", method="POST",
    headers={"Authorization": f"Bearer {token}", "Deriv-App-ID": "35onXgOn0RMkXWh1RSf5E", "Content-Type": "application/json"},
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.loads(r.read()); print("STATUS", r.status)
        url = body.get("data", {}).get("url", "")
        print("WS_URL_PREFIX", url.split("?")[0]); print("HAS_TOKEN", "?" in url)
except Exception as e:
    print("ERROR", e)
    if hasattr(e, "read"): print(e.read().decode()[:2000])
