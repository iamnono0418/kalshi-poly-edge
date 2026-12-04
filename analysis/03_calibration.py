import pandas as pd, numpy as np
m = pd.read_csv('joined.csv', low_memory=False)
m['capture_ts']=pd.to_datetime(m.capture_ts, utc=True, format='mixed')
m=m.sort_values('capture_ts')

def rel(df,label):
    b=np.array([0,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,.95,1.0])
    df=df.copy(); df['bk']=pd.cut(df.fair_yes,b,include_lowest=True)
    g=df.groupby('bk',observed=True).agg(n=('won','size'),pred=('fair_yes','mean'),act=('won','mean'))
    g['diff']=(g.act-g.pred)*100
    brier=((df.fair_yes-df.won)**2).mean()
    base=df.won.mean()
    bss=1-brier/((base-df.won)**2).mean()
    print(f"\n===== {label}  n={len(df)}  Brier={brier:.4f}  skill vs base={bss:+.3f} =====")
    print(g.rename(columns={'pred':'avg_price','act':'actual_rate','diff':'err_pts'}).round(4).to_string())
    return brier

print("### 1. NAIVE: every price observation, all rows")
rel(m,'all rows')

print("\n### 2. ONE ROW PER MARKET: last quote before settlement")
last=m.groupby('ticker',as_index=False).last()
rel(last,'last quote per market')

print("\n### 3. ONE ROW PER MARKET: first quote captured")
first=m.groupby('ticker',as_index=False).first()
rel(first,'first quote per market')

print("\n### 4. LAST QUOTE, BY LEAGUE")
for s,d in last.groupby('series'):
    br=((d.fair_yes-d.won)**2).mean()
    print(f"  {s:14s} n={len(d):5d}  Brier={br:.4f}  mean_price={d.fair_yes.mean():.3f}  mean_outcome={d.won.mean():.3f}")
