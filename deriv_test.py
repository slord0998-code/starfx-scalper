import os, urllib.request
token = os.environ["DERIV_TOKEN"].strip().strip('"').strip("'")
print("TOKEN_LEN", len(token), "PREFIX", token[:4], "SPACES", token.count(" "))
req = urllib.request.Request(
    "https://api.derivws.com/trading/v1/options/accounts",
    headers={"Authorization": f"Bearer {token}", "Deriv-App-ID": "35onXgOn0RMkXWh1RSf5E"},
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print("STATUS", r.status); print(r.read().decode()[:3000])
except Exception as e:
    print("ERROR", e)
    if hasattr(e, "read"): print(e.read().decode()[:3000])
