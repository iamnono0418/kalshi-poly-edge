import pandas as pd, numpy as np
c=pd.read_csv('captures.csv',low_memory=False); c['ts']=pd.to_datetime(c.capture_ts,utc=True,format='mixed')
mp=pd.read_csv('matched_events.csv'); uf=pd.read_csv('matched_ufc.csv')
K={'KXNHLGAME':'nhl','KXNFLGAME':'nfl','KXNBAGAME':'nba','KXUFCFIGHT':'ufc'}
k=c[(c.venue=='kalshi')&(c.series.isin(K))].copy(); k['subject']=k.ticker.str.rsplit('-',n=1).str[-1]
p=c[c.venue=='poly'].copy()

jobs=[]
for r in mp.itertuples():  # team sports: poly yes = first team in slug
    jobs.append((r.k_event,r.p_event,r.league,('subject',r.p_first)))
for r in uf.itertuples():  # ufc: poly yes = the kalshi ticker resolved by fighter name
    jobs.append((r.k_event,r.p_event,'ufc',('ticker',r.k_ticker_for_poly_yes)))
print("total event pairs:",len(jobs))

out=[]
for kev,pev,lg,(mode,key) in jobs:
    pk=p[p.event_ticker==pev][['ts','yes_bid','yes_ask','fair_yes']]
    kk=k[(k.event_ticker==kev)&((k.subject==key) if mode=='subject' else (k.ticker==key))]
    kk=kk[['ts','yes_bid','yes_ask','fair_yes','yes_bid_depth','yes_ask_depth']]
    if len(pk)<3 or len(kk)<3: continue
    j=pd.merge_asof(kk.sort_values('ts'),pk.sort_values('ts'),on='ts',direction='nearest',
                    tolerance=pd.Timedelta('35min'),suffixes=('_k','_p')).dropna(subset=['yes_bid_p'])
    if not len(j): continue
    j['league']=lg; j['k_event']=kev; out.append(j)
d=pd.concat(out,ignore_index=True)
d['k_spread']=d.yes_ask_k-d.yes_bid_k; d['p_spread']=d.yes_ask_p-d.yes_bid_p
d['mid_gap']=(d.fair_yes_k-d.fair_yes_p).abs()
d['best']=np.maximum(d.yes_bid_p-d.yes_ask_k, d.yes_bid_k-d.yes_ask_p)
d.to_csv('xvenue_all.csv',index=False)

print(f"\nALIGNED OBSERVATIONS: {len(d):,} across {d.k_event.nunique()} events")
print(d.groupby('league').agg(obs=('ts','size'),events=('k_event','nunique')).to_string())
print(f"\nmedian |midpoint gap|  {d.mid_gap.median()*100:.2f}c   mean {d.mid_gap.mean()*100:.2f}c")
print(f"median kalshi spread  {d.k_spread.median()*100:.2f}c | poly {d.p_spread.median()*100:.2f}c")
print(f"mean   kalshi spread  {d.k_spread.mean()*100:.2f}c | poly {d.p_spread.mean()*100:.2f}c")
print(f"\nEXECUTABLE edge: median {d.best.median()*100:+.2f}c  mean {d.best.mean()*100:+.2f}c")
print(f"  share positive {100*(d.best>0).mean():.2f}%  | >2c {100*(d.best>0.02).mean():.2f}%")
print("\nby league:")
for lg,g in d.groupby('league'):
    print(f"  {lg}: obs={len(g):6,} ev={g.k_event.nunique():4d} kspr={g.k_spread.median()*100:5.2f} "
          f"pspr={g.p_spread.median()*100:5.2f} |gap|={g.mid_gap.median()*100:5.2f} "
          f"exec={g.best.median()*100:+6.2f} pos%={100*(g.best>0).mean():5.2f}")
