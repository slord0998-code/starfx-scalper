import os, json, time
from datetime import datetime, timezone
from websocket import create_connection

TOKEN = os.environ["DERIV_TOKEN"]
SYMBOL = "R_100"
STAKE = 5
MAX_TRADES = 10

status = {"symbol": SYMBOL, "price": 0, "balance": 0, "pnl": 0,
          "wins": 0, "losses": 0, "trades": [], "updated": ""}

def save():
    status["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with open("status.json", "w") as f:
        json.dump(status, f, indent=2)
    print(status, flush=True)

def ema(prices, n):
    k = 2/(n+1); e = prices[0]
    for p in prices[1:]: e = p*k + e*(1-k)
    return e

ws = create_connection("wss://ws.binaryws.com/websockets/v3?app_id=1089")
def send(x):
    ws.send(json.dumps(x)); return json.loads(ws.recv())

auth = send({"authorize": TOKEN})
status["balance"] = auth["authorize"]["balance"]
save()
print("Logged in:", auth["authorize"]["loginid"], status["balance"])

for i in range(MAX_TRADES):
    hist = send({"ticks_history": SYMBOL, "count": 50, "end": "latest", "style": "ticks"})
    prices = hist["history"]["prices"]
    price = prices[-1]
    fast, slow = ema(prices, 5), ema(prices, 13)
    direction = "CALL" if fast > slow else "PUT"
    status["price"] = price
    print(f"Trade {i+1}: price={price} fast={fast:.2f} slow={slow:.2f} -> {direction}", flush=True)

    buy = send({"buy": 1, "price": STAKE, "parameters": {
        "amount": STAKE, "basis": "stake", "contract_type": direction,
        "currency": "USD", "duration": 5, "duration_unit": "t", "symbol": SYMBOL}})
    if "error" in buy:
        print("Buy error:", buy["error"]); break
    cid = buy["buy"]["contract_id"]
    time.sleep(12)
    c = send({"proposal_open_contract": 1, "contract_id": cid})["proposal_open_contract"]
    profit = float(c.get("profit", 0))
    status["pnl"] = round(status["pnl"] + profit, 2)
    status["balance"] = round(status["balance"] + profit, 2)
    status["wins" if profit > 0 else "losses"] += 1
    status["trades"].insert(0, {"time": status["updated"], "direction": direction,
        "price": price, "stake": STAKE, "profit": profit})
    save()
    if status["pnl"] <= -25:
        print("Stop loss hit"); break

ws.close()
print("DONE pnl=", status["pnl"])
