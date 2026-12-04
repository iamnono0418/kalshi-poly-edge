import pandas as pd, numpy as np
p = pd.read_csv('pre_event.csv', low_memory=False)
p['yes_mid']=(p.yes_bid+p.yes_ask)/2; p['no_mid']=(p.no_bid+p.no_ask)/2
p['sum_mid']=p.yes_mid+p.no_mid
p=p[(p.sum_mid>0.8)&(p.sum_mid<1.3)&(p.yes_mid>0)&(p.no_mid>0)].copy()
print("markets after sanity filter:",len(p))
print("overround (sum_mid-1):",(p.sum_mid-1).describe()[['mean','50%','min','max']].round(4).to_dict())

# is vig asymmetric by price level?
p['prop']=p.yes_mid/p.sum_mid
print("\n### overround by proportional-price bucket (is the vig loaded on longshots?)")
p['pb']=pd.cut(p.prop,[0,.2,.35,.5,.65,.8,1.0],include_lowest=True)
print(p.groupby('pb',observed=True).agg(n=('prop','size'),mean_overround=('sum_mid',lambda s:(s-1).mean())).round(4).to_string())

# alternative de-vig: odds-ratio (power) method, solve k so that sum of p^(1/k) style = 1
def logit(x): return np.log(x/(1-x))
def inv(z): return 1/(1+np.exp(-z))
from scipy.optimize import brentq
def or_devig(y,n):
    # find c such that inv(logit(y)+c) + inv(logit(n)+c) == 1  -> shifts both in log-odds
    f=lambda c: inv(logit(y)+c)+inv(logit(n)+c)-1
    try: c=brentq(f,-5,5)
    except Exception: return np.nan
    return inv(logit(y)+c)
p['or_fair']=[or_devig(a,b) for a,b in zip(p.yes_mid.clip(1e-4,1-1e-4),p.no_mid.clip(1e-4,1-1e-4))]
p=p[p.or_fair.notna()]
print("\nproportional vs odds-ratio de-vig, correlation:",round(p[['prop','or_fair']].corr().iloc[0,1],5))
print("mean abs difference (pts):",round((p.prop-p.or_fair).abs().mean()*100,3))

b=np.array([0,.2,.3,.4,.5,.6,.7,.8,1.0])
for col,label in [('fair_yes','YOUR fair_yes (as captured)'),('prop','proportional de-vig'),('or_fair','odds-ratio de-vig')]:
    d=p.copy(); d['bk']=pd.cut(d[col],b,include_lowest=True)
    g=d.groupby('bk',observed=True).agg(n=('won','size'),price=(col,'mean'),actual=('won','mean'))
    g['err']=(g.actual-g.price)*100
    br=((d[col]-d.won)**2).mean()
    print(f"\n=== {label}  Brier={br:.4f} ===")
    print(g[['n','price','actual','err']].round(3).to_string())
