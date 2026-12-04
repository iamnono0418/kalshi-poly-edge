"""Robustness: does the cross-venue result depend on the match tolerance?

The two collectors run back-to-back in one cycle (run log: Kalshi 02:26:21,
Poly 02:26:24). The 35-minute merge tolerance is a safety net for cycles where
one leg is missing, not a statement about how sloppy the data is. This checks
that by re-running the headline at 2 minutes and comparing.
"""
import pandas as pd, numpy as np
c=pd.read_csv('captures.csv',low_memory=False); c['ts']=pd.to_datetime(c.capture_ts,utc=True,format='mixed')

k=c[c.venue=='kalshi'].ts.drop_duplicates().sort_values()
p=c[c.venue=='poly'].ts.drop_duplicates().sort_values()
m=pd.merge_asof(pd.DataFrame({'k':k}),pd.DataFrame({'p':p,'p2':p}),left_on='k',right_on='p',
                direction='nearest',tolerance=pd.Timedelta('2h')).dropna()
off=(m.k-m.p2).dt.total_seconds().abs()
print(f"cycle offset: median {off.median():.0f}s | {100*(off<60).mean():.1f}% within 60s")

mp=pd.read_csv('matched_events.csv'); uf=pd.read_csv('matched_ufc.csv')
K={'KXNHLGAME','KXNFLGAME','KXNBAGAME','KXUFCFIGHT'}
kk=c[(c.venue=='kalshi')&(c.series.isin(K))].copy(); kk['subject']=kk.ticker.str.rsplit('-',n=1).str[-1]
pp=c[c.venue=='poly'].copy()
jobs =[(r.k_event,r.p_event,('subject',r.p_first)) for r in mp.itertuples()]
jobs+=[(r.k_event,r.p_event,('ticker',r.k_ticker_for_poly_yes)) for r in uf.itertuples()]

for tol in ['2min','10min','35min']:
    out=[]
    for kev,pev,(mode,key) in jobs:
        a=pp[pp.event_ticker==pev][['ts','yes_bid','yes_ask','fair_yes']]
        b=kk[(kk.event_ticker==kev)&((kk.subject==key) if mode=='subject' else (kk.ticker==key))][['ts','yes_bid','yes_ask','fair_yes']]
        if len(a)<3 or len(b)<3: continue
        j=pd.merge_asof(b.sort_values('ts'),a.sort_values('ts'),on='ts',direction='nearest',
                        tolerance=pd.Timedelta(tol),suffixes=('_k','_p')).dropna(subset=['yes_bid_p'])
        if len(j): out.append(j)
    z=pd.concat(out,ignore_index=True)
    z['gap']=(z.fair_yes_k-z.fair_yes_p).abs()
    z['best']=np.maximum(z.yes_bid_p-z.yes_ask_k, z.yes_bid_k-z.yes_ask_p)
    print(f"tolerance={tol:6s} n={len(z):6,} median|gap|={z.gap.median()*100:.2f}c "
          f"median_exec={z.best.median()*100:+.2f}c pos%={100*(z.best>0).mean():.2f} >2c%={100*(z.best>0.02).mean():.2f}")
