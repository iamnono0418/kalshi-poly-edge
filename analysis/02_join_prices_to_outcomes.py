import pandas as pd, numpy as np
c = pd.read_csv('captures.csv', low_memory=False)
o = pd.read_csv('outcomes_clean.csv')
print("captures:",len(c),"| venue counts:",c.venue.value_counts().to_dict())

k = c[c.venue=='kalshi'].copy()
print("kalshi price rows:",len(k),"| unique markets:",k.ticker.nunique())

res = o.set_index('ticker')['result']
k['result'] = k.ticker.map(res)
k['won'] = (k.result=='yes').astype(float)
m = k[k.result.notna()].copy()
print(f"\nJOINED: {len(m)} rows ({100*len(m)/len(k):.1f}% of kalshi rows)")
print(f"markets with a known outcome: {m.ticker.nunique()} of {k.ticker.nunique()} ({100*m.ticker.nunique()/k.ticker.nunique():.1f}%)")
print("\nmatched by series:")
print(m.groupby('series').agg(price_rows=('ticker','size'),markets=('ticker','nunique')).to_string())
print("\nUNMATCHED by series:")
u=k[k.result.isna()]
print(u.groupby('series').agg(price_rows=('ticker','size'),markets=('ticker','nunique')).to_string())
m.to_csv('joined.csv',index=False)
print("\nwrote joined.csv  rows=",len(m))
print("\nfair_yes:",m.fair_yes.describe()[['count','mean','min','max']].to_dict())
print("nulls:",m[['fair_yes','yes_bid','yes_ask','yes_ask_depth','yes_bid_depth']].isna().sum().to_dict())
print("\nobs per market:",m.groupby('ticker').size().describe()[['mean','50%','max']].to_dict())
