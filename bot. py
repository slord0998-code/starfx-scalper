import json, os, urllib.request, random
from datetime import datetime, timezone

def load(p,d):
    try:
        with open(p) as f: return json.load(f)
    except: return d

def save(p,d):
    with open(p,"w") as f: json.dump(d,f,indent=2)

def get_price():
    url="https://api.gold-api.com/price/XAU"
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=20) as r:
        return float(json.load(r)["price"])

cfg=load("config.json",{})
state=load("state.json",{
 "balance":cfg.get("starting_balance",10),
 "open_trade":None,"history":[],"prices":[],
 "stats":{},"consecutive_losses":0,
 "ai_paused":False,"ai_reason":"",
 "shadow":{"trades":0,"profit":0,"active":False,"params":{}},
 "last_run":""
})
now=datetime.now(timezone.utc)
state["last_run"]=now.isoformat()
try:
    price=get_price()
except Exception as e:
    state["ai_reason"]=f"Price error: {e}"
    save("state.json",state); raise SystemExit

prices=state["prices"]+[price]
state["prices"]=prices[-100:]
units=0.1

# Close open trade
t=state["open_trade"]
if t:
    move=(price-t["entry"]) if t["side"]=="BUY" else (t["entry"]-price)
    pnl=round(move*units,2)
    if move>=t["tp"] or move<=-t["sl"]:
        state["balance"]=round(state["balance"]+pnl,2)
        t.update({"exit":price,"pnl":pnl,"closed":now.isoformat()})
        state["history"]=(state["history"]+[t])[-200:]
        s=state["stats"].setdefault(t["strategy"],{"trades":0,"wins":0,"profit":0})
        s["trades"]+=1; s["profit"]=round(s["profit"]+pnl,2)
        s["wins"]+=1 if pnl>0 else 0
        state["consecutive_losses"]=0 if pnl>0 else state["consecutive_losses"]+1
        state["open_trade"]=None

# Adaptive AI pause
vol=max(prices[-12:])-min(prices[-12:]) if len(prices)>=12 else 0
state["ai_paused"]=False; state["ai_reason"]=""
if cfg.get("ai_can_pause_all"):
    if state["consecutive_losses"]>=cfg["risk"]["max_consecutive_losses"]:
        state["ai_paused"]=True; state["ai_reason"]="5 losses in a row"
    if vol>25:
        state["ai_paused"]=True; state["ai_reason"]="Volatility spike"

# AI Lab shadow mode after bad losing
if cfg.get("ai_strategy_lab") and state["consecutive_losses"]>=3:
    if not state["shadow"]["active"]:
        state["shadow"]={"trades":0,"profit":0,"active":True,
        "params":{"lookback":random.choice([10,20,30,40]),
        "tp":random.choice([3,4,5,6]),"sl":random.choice([1.5,2,2.5])}}

# Open new trade
if not state["open_trade"] and not state["ai_paused"] and len(prices)>=20:
    side=None; strat=None
    look=prices[-20:]; hi=max(look); lo=min(look)
    enabled=cfg.get("strategies",{})
    # S&R Bounce
    if enabled.get("sr_bounce"):
        if price<=lo+1.5 and price>prices[-2]: side,strat="BUY","sr_bounce"
        elif price>=hi-1.5 and price<prices[-2]: side,strat="SELL","sr_bounce"
    # Session Breakout London 7-10 UTC / NY 12-15 UTC
    if not side and enabled.get("session_breakout") and now.hour in [7,8,9,12,13,14]:
        if price>hi: side,strat="BUY","session_breakout"
        elif price<lo: side,strat="SELL","session_breakout"
    if side:
        tp=cfg["risk"]["base_tp_usd"]; sl=cfg["risk"]["base_sl_usd"]
        if cfg.get("adaptive_ai"):
            if vol>12: tp,sl=6,3
            elif vol<5: tp,sl=3,1.5
        state["open_trade"]={"side":side,"strategy":strat,
        "entry":price,"tp":tp,"sl":sl,"opened":now.isoformat()}

state["last_price"]=price
state["volatility"]=round(vol,2)
save("state.json",state)
print(state)
