import pandas as pd, numpy as np
m = pd.read_csv('joined.csv', low_memory=False)
o = pd.read_csv('outcomes_clean.csv')
m['capture_ts']=pd.to_datetime(m.capture_ts, utc=True, format='mixed')
st=pd.to_datetime(o.set_index('ticker')['settlement_ts'], utc=True, format='mixed')
m['settle']=m.ticker.map(st)
m['hrs_to_settle']=(m.settle-m.capture_ts).dt.total_seconds()/3600
m=m[m.hrs_to_settle.notna()]
print("hrs_to_settle:",m.hrs_to_settle.describe()[['min','25%','50%','75%','max']].round(1).to_dict())
print("negative (captured after settlement):",(m.hrs_to_settle<0).sum())

def brier(d): return ((d.fair_yes-d.won)**2).mean()

print("\n### Brier by time-to-settlement band (one obs per market, closest to band edge)")
bands=[(0,2),(2,6),(6,12),(12,24),(24,48),(48,120),(120,10000)]
for lo,hi in bands:
    d=m[(m.hrs_to_settle>=lo)&(m.hrs_to_settle<hi)]
    if len(d)==0: continue
    pick=d.loc[d.groupby('ticker').hrs_to_settle.idxmin()]
    print(f"  {lo:4d}-{hi:<5d}h  markets={pick.ticker.nunique():5d}  Brier={brier(pick):.4f}  mean_price={pick.fair_yes.mean():.3f}")

print("\n### PRE-EVENT ONLY: last quote at least 2h before settlement")
pre=m[m.hrs_to_settle>=2]
pick=pre.loc[pre.groupby('ticker').hrs_to_settle.idxmin()]
print(f"markets={len(pick)}  Brier={brier(pick):.4f}")
b=np.array([0,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,.95,1.0])
pick=pick.copy(); pick['bk']=pd.cut(pick.fair_yes,b,include_lowest=True)
g=pick.groupby('bk',observed=True).agg(n=('won','size'),avg_price=('fair_yes','mean'),actual=('won','mean'))
g['err_pts']=(g.actual-g.avg_price)*100
print(g.round(4).to_string())
print("\n### same, by league")
for s,d in pick.groupby('series'):
    print(f"  {s:14s} n={len(d):5d} Brier={brier(d):.4f}")
pick.to_csv('pre_event.csv',index=False)
