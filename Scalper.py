import os, json, asyncio, urllib.request, websockets
TOKEN = os.environ["DERIV_TOKEN"].strip()
ACCOUNT = "DOT94741755"; SYMBOL = "R_100"; STAKE = 60; MAX_TRADES = 10

def ws_url():
    req = urllib.request.Request(f"https://api.derivws.com/trading/v1/options/accounts/{ACCOUNT}/otp", data=b"{}", method="POST", headers={"Authorization": f"Bearer {TOKEN}", "Deriv-App-ID": "35onXgOn0RMkXWh1RSf5E", "Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())["data"]["url"]

def ema(prices, n):
    k = 2/(n+1); e = prices[0]
    for p in prices[1:]: e = p*k + e*(1-k)
    return e

async def call(ws, payload, msg_type):
    await ws.send(json.dumps(payload))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("msg_type") == msg_type or "error" in msg: return msg

async def main():
    pnl = 0; trades = 0; last_signal = None
    async with websockets.connect(ws_url()) as ws:
        while trades < MAX_TRADES and -180 < pnl < 180:
            msg = await call(ws, {"ticks_history": SYMBOL, "count": 100, "end": "latest", "style": "ticks"}, "history")
            prices = msg["history"]["prices"]
            fast, slow = ema(prices, 5), ema(prices, 13)
            signal = "CALL" if fast > slow else "PUT"
            print(f"price={prices[-1]} ema5={fast:.2f} ema13={slow:.2f} signal={signal} pnl={pnl:.2f}", flush=True)
            if signal == last_signal:
                await asyncio.sleep(4); continue
            last_signal = signal
            prop = await call(ws, {"proposal": 1, "amount": STAKE, "basis": "stake", "contract_type": signal, "currency": "USD", "duration": 5, "duration_unit": "t", "underlying_symbol": SYMBOL}, "proposal")
            if "error" in prop: print("PROPOSAL_ERROR", prop["error"]); break
            p = prop["proposal"]; print("PROPOSAL", p["id"], p["ask_price"], "payout", p.get("payout"), flush=True)
            buy = await call(ws, {"buy": p["id"], "price": p["ask_price"]}, "buy")
            if "error" in buy: print("BUY_ERROR", buy["error"]); break
            cid = buy["buy"]["contract_id"]; trades += 1
            print(f"TRADE {trades} {signal} contract={cid}", flush=True)
            await asyncio.sleep(16)
            for _ in range(10):
                poc = await call(ws, {"proposal_open_contract": 1, "contract_id": cid}, "proposal_open_contract")
                c = poc.get("proposal_open_contract", {})
                if c.get("is_sold"): break
                await asyncio.sleep(3)
            profit = float(c.get("profit", 0)); pnl += profit
            print(f"RESULT profit={profit:.2f} total_pnl={pnl:.2f}", flush=True)
    print("DONE trades=", trades, "pnl=", round(pnl, 2))
asyncio.run(main())
