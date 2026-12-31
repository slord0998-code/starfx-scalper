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
        await ws.send(json.dumps({"ticks_history": "R_100", "count": 20, "end": "latest", "style": "ticks"}))
        msg = json.loads(await ws.recv())
        print("TICKS", msg.get("history", {}).get("prices", [])[-5:], msg.get("error"))
        await ws.send(json.dumps({"proposal": 1, "amount": 1, "basis": "stake", "contract_type": "CALL", "currency": "USD", "duration": 5, "duration_unit": "t", "symbol": "R_100"}))
        print("PROPOSAL", (await ws.recv())[:1200])
asyncio.run(main())
