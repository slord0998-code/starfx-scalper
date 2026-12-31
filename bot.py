import json,statistics,urllib.request,csv,io
from datetime import datetime,timezone
STATE="state.json";CONFIG="config.json"
def load(p,d):
 try:
  with open(p) as f:return json.load(f)
 except:return d
def fetch_price():
 try:
  req=urllib.request.Request("https://api.gold-api.com/price/XAU",headers={"User-Agent":"Mozilla/5.0"})
  with urllib.request.urlopen(req,timeout=15) as r:return float(json.load(r)["price"])
 except Exception as e:print(e)
 req=urllib.request.Request("https://stooq.com/q/l/?s=xauusd&f=sd2t2ohlcv&h&e=csv",headers={"User-Agent":"Mozilla/5.0"})
 with urllib.request.urlopen(req,timeout=15) as r:rows=list(csv.DictReader(io.StringIO(r.read().decode())))
 return float(rows[0]["Close"])
def ema(a,n):
 k=2/(n+1);e=a[0]
 for x in a[1:]:e=x*k+e*(1-k)
 return e
def rsi(a,n=14):
 if len(a)<=n:return 50
 g=sum(max(a[i]-a[i-1],0) for i in range(len(a)-n,len(a)))/n
 l=sum(max(a[i-1]-a[i],0) for i in range(len(a)-n,len(a)))/n
 return 100 if l==0 else 100-100/(1+g/l)

state=load(STATE,{});cfg=load(CONFIG,{})
price=fetch_price();now=datetime.now(timezone.utc).isoformat()
prices=[float(x["price"] if isinstance(x,dict) else x) for x in state.get("prices",[])]
prices=(prices+[price])[-200:]
state.update(prices=prices,last_price=price,last_run=now)
state["balance"]=float(state.get("balance",10));state["history"]=state.get("history",[])
state["stats"]=state.get("stats",{});state["open_trade"]=state.get("open_trade")
state["cooldown"]=int(state.get("cooldown",0));state["shadow"]={"active":False}
state["volatility"]=round(statistics.pstdev(prices[-20:]),4) if len(prices)>1 else 0
just_closed=False;t=state["open_trade"]

if t:
 side,entry,tp,sl=t["side"],float(t["entry"]),float(t["tp"]),float(t["sl"])
 diff=price-entry if side=="BUY" else entry-price
 hit="TP" if(side=="BUY" and price>=tp)or(side=="SELL" and price<=tp) else "SL" if(side=="BUY" and price<=sl)or(side=="SELL" and price>=sl) else None
 if hit:
  pnl=round(diff*.1,2);state["balance"]=round(state["balance"]+pnl,2)
  state["history"].append({**t,"exit":price,"result":hit,"pnl":pnl,"closed_at":now})
  st=state["stats"].setdefault("v4_strict",{"wins":0,"losses":0,"pnl":0})
  st["wins" if pnl>0 else "losses"]+=1;st["pnl"]=round(st["pnl"]+pnl,2)
  state["open_trade"]=None;state["signal"]="CLOSED "+hit;state["cooldown"]=3;just_closed=True
  state["reason"]=f"{side} closed {hit} pnl {pnl}, cooldown 3"
 elif diff>=1.5 and not t.get("breakeven"):
  t["sl"]=entry;t["breakeven"]=True;state["open_trade"]=t
  state["signal"]=side;state["reason"]="Breakeven locked 🛡️"
 elif diff>=3:
  new_sl=round(price-1.5,2) if side=="BUY" else round(price+1.5,2)
  if(side=="BUY" and new_sl>t["sl"])or(side=="SELL" and new_sl<t["sl"]):t["sl"]=new_sl
  state["open_trade"]=t;state["signal"]=side;state["reason"]="Trailing stop active"

if len(prices)>=30:
 e9,e21,e50=ema(prices,9),ema(prices,21),ema(prices,50);r=rsi(prices)
 hi,lo=max(prices[-20:-1]),min(prices[-20:-1])
 votes={"ema_trend":"BUY" if e9>e21 else "SELL",
 "big_trend":"BUY" if price>e50 else "SELL",
 "rsi":"BUY" if r>=50 else "SELL",
 "smc":"BUY" if price>hi else "SELL" if price<lo else "HOLD",
 "sr_bounce":"BUY" if price<=lo*1.0005 else "SELL" if price>=hi*.9995 else "HOLD",
 "session_breakout":"BUY" if price>hi else "SELL" if price<lo else "HOLD"}
 buys=list(votes.values()).count("BUY");sells=list(votes.values()).count("SELL")
 state.update(votes=votes,rsi=round(r,2),ema9=round(e9,2),ema21=round(e21,2))
 if not state["open_trade"] and not just_closed:
  if state["cooldown"]>0:
   state["signal"]="COOLDOWN";state["reason"]=f"Waiting {state['cooldown']} cycle(s)"
   state["cooldown"]-=1
  else:
   side=None;block=""
   if buys>=3 and buys>sells and e9>e21 and price>e21:
    side="BUY"
    if r>65:block=f"BUY blocked RSI {r:.1f} too hot"
   elif sells>=3 and sells>buys and e9<e21 and price<e21:
    side="SELL"
    if r<35:block=f"SELL blocked RSI {r:.1f} too cold"
   else:block=f"No strict trend BUY {buys} SELL {sells} RSI {r:.1f}"
   if block:
    state["signal"]="HOLD";state["reason"]=block
   else:
    vol=max(state["volatility"],.5);tp_pts=round(min(5,max(3,vol*2)),2);sl_pts=round(min(3,max(2,vol*1.2)),2)
    state["open_trade"]={"side":side,"entry":price,"strategy":"v4_strict","opened_at":now,
     "tp":round(price+tp_pts,2) if side=="BUY" else round(price-tp_pts,2),
     "sl":round(price-sl_pts,2) if side=="BUY" else round(price+sl_pts,2)}
    state["signal"]=side;state["reason"]=f"STRICT {side} votes B{buys} S{sells} RSI {r:.1f} TP{tp_pts} SL{sl_pts}"
elif not state["open_trade"]:
 state["signal"]="LEARNING";state["reason"]=f"{len(prices)}/30 prices"

with open(STATE,"w") as f:json.dump(state,f,indent=2)
print(price,state.get("signal"),state.get("reason"))
    
