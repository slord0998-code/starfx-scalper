import json, os, statistics, urllib.request, csv, io
from datetime import datetime, timezone

STATE="state.json"; CONFIG="config.json"
def load(p,d):
    try:
        with open(p) as f: return json.load(f)
    except: return d
def fetch_price():
    try:
        req=urllib.request.Request("https://api.gold-api.com/price/XAU",headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=15) as r:
            return float(json.load(r)["price"])
    except Exception as e:
        print("gold-api failed",e)
    req=urllib.request.Request("https://stooq.com/q/l/?s=xauusd&f=sd2t2ohlcv&h&e=csv",headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=15) as r:
        rows=list(csv.DictReader(io.StringIO(r.read().decode())))
    return float(rows[0]["Close"])
def ema(a,n):
    k=2/(n+1); e=a[0]
    for x in a[1:]: e=x*k+e*(1-k)
    return e
def rsi(a,n=14):
    if len(a)<=n: return 50
    gains=[]; losses=[]
    for i in range(len(a)-n,len(a)):
        d=a[i]-a[i-1]; gains.append(max(d,0)); losses.append(max(-d,0))
    ag=sum(gains)/n; al=sum(losses)/n
    return 100 if al==0 else 100-100/(1+ag/al)
def find_cfg(cfg,words,default):
    def walk(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if any(w in k.lower() for w in words) and isinstance(v,(int,float)): return v
                x=walk(v)
                if x is not None: return x
        return None
    v=walk(cfg); return default if v is None else v
def enabled(cfg,name):
    s=cfg.get("strategies",{})
    for k,v in s.items():
        if name in k.lower(): return bool(v)
    return True

state=load(STATE,{})
cfg=load(CONFIG,{})
price=fetch_price()
prices=state.get("prices",[])
prices=[float(x["price"] if isinstance(x,dict) else x) for x in prices]
prices.append(price); prices=prices[-200:]
state["prices"]=prices
state["last_price"]=price
state["balance"]=float(state.get("balance",10))
state["history"]=state.get("history",[])
state["stats"]=state.get("stats",{})
state["open_trade"]=state.get("open_trade")
state["shadow"]=state.get("shadow",{"active":False})
now=datetime.now(timezone.utc).isoformat()
state["last_run"]=now
state["volatility"]=round(statistics.pstdev(prices[-20:]),4) if len(prices)>1 else 0

# Close open trade first
t=state["open_trade"]
if t:
    side=t["side"]; tp=float(t["tp"]); sl=float(t["sl"])
    hit=None
    if side=="BUY":
        if price>=tp: hit="TP"
        elif price<=sl: hit="SL"
    else:
        if price<=tp: hit="TP"
        elif price>=sl: hit="SL"
    if hit:
        diff=(price-float(t["entry"])) if side=="BUY" else (float(t["entry"])-price)
        pnl=round(diff*0.1,2)
        state["balance"]=round(state["balance"]+pnl,2)
        trade={**t,"exit":price,"result":hit,"pnl":pnl,"closed_at":now}
        state["history"].append(trade)
        st=state["stats"].setdefault(t.get("strategy","mixed"),{"wins":0,"losses":0,"pnl":0})
        st["wins" if pnl>0 else "losses"]+=1; st["pnl"]=round(st["pnl"]+pnl,2)
        state["open_trade"]=None
        state["signal"]="CLOSED "+hit
        state["reason"]=f"{side} closed {hit} pnl {pnl}"
        print(state["signal"],state["reason"])

votes={}
if len(prices)>=20 and not state["open_trade"]:
    e9,e21=ema(prices,9),ema(prices,21); r=rsi(prices)
    hi,lo=max(prices[-20:-1]),min(prices[-20:-1])
    if enabled(cfg,"ema"): votes["ema_trend"]="BUY" if e9>e21 else "SELL"
    if enabled(cfg,"rsi"): votes["rsi"]="BUY" if r<35 else "SELL" if r>65 else "HOLD"
    if enabled(cfg,"smc"): votes["smc"]="BUY" if price>hi else "SELL" if price<lo else "HOLD"
    if enabled(cfg,"sr"): votes["sr_bounce"]="BUY" if price<=lo*1.0005 else "SELL" if price>=hi*0.9995 else "HOLD"
    if enabled(cfg,"breakout") or enabled(cfg,"session"):
        votes["session_breakout"]="BUY" if price>hi else "SELL" if price<lo else "HOLD"
    buys=list(votes.values()).count("BUY"); sells=list(votes.values()).count("SELL")
    state["votes"]=votes; state["rsi"]=round(r,2)
    state["ema9"]=round(e9,2); state["ema21"]=round(e21,2)
    tp_pts=float(find_cfg(cfg,["tp_points","take_profit","tp"],3))
    sl_pts=float(find_cfg(cfg,["sl_points","stop_loss","sl"],2))
    if tp_pts>20: tp_pts=3
    if sl_pts>20: sl_pts=2
    side=None
    if buys>=2 and buys>sells: side="BUY"
    if sells>=2 and sells>buys: side="SELL"
    if side:
        state["open_trade"]={
            "side":side,"entry":price,"strategy":"mixed_vote","opened_at":now,
            "tp":round(price+tp_pts,2) if side=="BUY" else round(price-tp_pts,2),
            "sl":round(price-sl_pts,2) if side=="BUY" else round(price+sl_pts,2)}
        state["signal"]=side
        state["reason"]=f"Votes BUY {buys} SELL {sells} RSI {r:.1f} EMA9 {e9:.2f} EMA21 {e21:.2f}"
    else:
        state["signal"]="HOLD"
        state["reason"]=f"No majority BUY {buys} SELL {sells} RSI {r:.1f} EMA9 {e9:.2f} EMA21 {e21:.2f}"
elif not state["open_trade"]:
    state["signal"]="LEARNING"; state["reason"]=f"{len(prices)}/20 prices"

with open(STATE,"w") as f: json.dump(state,f,indent=2)
print(price,state.get("signal"),state.get("reason"))
