import os, json, asyncio, urllib.request, websockets
token = os.environ["DERIV_TOKEN"].strip()
req = urllib.request.Request(
    "https://api.derivws.com/trading/v1/options/accounts/DOT94741755/otp",
    data=b"{}", method="POST",
    headers={"Authorization": f"Bearer {token}", "Deriv-App-ID": "35onXgOn0RMkXWh1RSf5E", "Content-Type": "application/json"},
)
url = json.loads(urllib.request.urlopen(req).read())["data"]["url"]

async def main():
    async with websockets.connect(url) as ws:
        await ws.send(json.dumps({"balance": 1}))
        print("BALANCE", (await ws.recv())[:1000])
        await ws.send(json.dumps({"active_symbols": "brief"}))
        msg = json.loads(await ws.recv())
        syms = [s.get("symbol") or s.get("underlying_symbol") for s in msg.get("active_symbols", [])]
        print("SYMBOLS", [s for s in syms if s and ("100" in s or "R_" in s)][:30])
asyncio.run(main())
