import os, json, time, requests
from datetime import datetime, timezone
from websocket import create_connection

TOKEN = os.environ["DERIV_TOKEN"]
APP_ID = os.environ["DERIV_APP_ID"]
ACCOUNT = "DOT94741755"
SYMBOL, STAKE, MAX_TRADES = "R_100", 5, 10

status = {"symbol": SYMBOL, "price": 0, "balance": 0, "pnl": 0,
          "wins": 0, "losses": 0, "trades": [], "updated": ""}

def save():
    status["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    json.dump(status, open("status.json", "w"), indent=2)
    print(status, flush=True)

def ema(p, n):
    k = 2/(n+1); e = p[0]
    for x in p[1:]: e = x*k + e*(1-k)
    return e

r = requests.post(
    f"https://api.derivws.com/trading/v1/options/accounts/{ACCOUNT}/otp",
    headers={"Authorization": f"Bearer {TOKEN}", "Deriv-App-ID": APP_ID})
print("OTP status:", r.status_code, r.text[:300], flush=True)
ws_url = r.json()["data"]["url"]

ws = create_connection(ws_url)
def send(x):
    ws.send(json.dumps(x)); return json.loads(ws.recv())

bal = send({"balance": 1})
print("Balance reply:", bal, flush=True)
status["balance"] = bal.get("balance", {}).get("balance", 0)
save()

for i in range(MAX_TRADES):
    hist = send({"ticks_history": SYMBOL, "count": 50, "end": "latest", "style": "ticks"})
    prices = hist["history"]["prices"]; price = prices[-1]
    direction = "CALL" if ema(prices, 5) > ema(prices, 13) else "PUT"
    status["price"] = price
    print(f"Trade {i+1}: {price} -> {direction}", flush=True)
    buy = send({"buy": 1, "price": STAKE, "parameters": {
        "amount": STAKE, "basis": "stake", "contract_type": direction,
          "currency": "USD", "duration": 5, "duration_unit": "t", "underlying_symbol": SYMBOL}})
    print("Buy:", buy, flush=True)
    if "error" in buy: break
    time.sleep(12)
    c = send({"proposal_open_contract": 1, "contract_id": buy["buy"]["contract_id"]})["proposal_open_contract"]
    profit = float(c.get("profit", 0))
    status["pnl"] = round(status["pnl"] + profit, 2)
    status["balance"] = round(status["balance"] + profit, 2)
    status["wins" if profit > 0 else "losses"] += 1
    status["trades"].insert(0, {"direction": direction, "price": price, "stake": STAKE, "profit": profit})
    save()
    if status["pnl"] <= -25: break

ws.close(); print("DONE pnl=", status["pnl"])
