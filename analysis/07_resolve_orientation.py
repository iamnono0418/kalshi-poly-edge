import pandas as pd, numpy as np
c=pd.read_csv('captures.csv',low_memory=False); c['ts']=pd.to_datetime(c.capture_ts,utc=True,format='mixed')
mp=pd.read_csv('matched_events.csv'); mp['gdate']=pd.to_datetime(mp.gdate)
K={'KXNHLGAME':'nhl','KXNFLGAME':'nfl','KXNBAGAME':'nba'}
k=c[(c.venue=='kalshi')&(c.series.isin(K))].copy(); k['subject']=k.ticker.str.rsplit('-',n=1).str[-1]
p=c[(c.venue=='poly')].copy()
p['spread']=p.yes_ask-p.yes_bid; k['spread']=k.yes_ask-k.yes_bid

# median poly price per event, and median kalshi price for the p_first team
pm=p.groupby('event_ticker').agg(p_mid=('fair_yes','median'),p_spread=('spread','median'),p_n=('fair_yes','size'))
kk=k.groupby(['event_ticker','subject']).agg(k_mid=('fair_yes','median'),k_spread=('spread','median'),k_n=('fair_yes','size')).reset_index()

rows=[]
for r in mp.itertuples():
    if r.p_event not in pm.index: continue
    pv=pm.loc[r.p_event]
    sub=kk[(kk.event_ticker==r.k_event)]
    if len(sub)!=2: continue
    first=sub[sub.subject==r.p_first]; second=sub[sub.subject==r.p_second]
    if len(first)!=1 or len(second)!=1: continue
    kf=first.iloc[0].k_mid; ks=second.iloc[0].k_mid
    rows.append(dict(k_event=r.k_event,p_event=r.p_event,league=r.league,
        p_first=r.p_first,p_second=r.p_second,p_mid=pv.p_mid,p_spread=pv.p_spread,p_n=pv.p_n,
        k_first=kf,k_second=ks,k_spread=first.iloc[0].k_spread,k_n=first.iloc[0].k_n))
d=pd.DataFrame(rows)
d['err_if_first']=(d.p_mid-d.k_first).abs()
d['err_if_second']=(d.p_mid-d.k_second).abs()
d['orient']=np.where(d.err_if_first<=d.err_if_second,'first','second')
print("events resolved:",len(d))
print("\norientation vote:",d.orient.value_counts().to_dict())
print("by league:"); print(d.groupby(['league','orient']).size().to_string())
print("\nmedian |err| under chosen orientation:",d[['err_if_first','err_if_second']].min(axis=1).median().round(4))
print("median |err| under WRONG orientation:",d[['err_if_first','err_if_second']].max(axis=1).median().round(4))
amb=(d.err_if_first-d.err_if_second).abs()
print("ambiguous events (|diff| < 0.05):",(amb<0.05).sum(),"of",len(d))
d.to_csv('oriented.csv',index=False)
print("\nsample:"); print(d[['league','p_first','p_second','p_mid','k_first','k_second','orient']].head(10).round(3).to_string(index=False))
