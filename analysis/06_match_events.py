import pandas as pd, numpy as np, re, itertools
from collections import defaultdict
c=pd.read_csv('captures.csv',low_memory=False)
c['ts']=pd.to_datetime(c.capture_ts,utc=True,format='mixed')

K={'KXNHLGAME':'nhl','KXNFLGAME':'nfl','KXNBAGAME':'nba'}
k=c[(c.venue=='kalshi')&(c.series.isin(K))].copy()
k['league']=k.series.map(K)
k['subject']=k.ticker.str.rsplit('-',n=1).str[-1]
k['kdate']=k.event_ticker.str.extract(r'-(\d{2}[A-Z]{3}\d{2})')[0]
MON={'JAN':1,'FEB':2,'MAR':3,'APR':4,'MAY':5,'JUN':6,'JUL':7,'AUG':8,'SEP':9,'OCT':10,'NOV':11,'DEC':12}
def kd(s):
    if not isinstance(s,str): return pd.NaT
    return pd.Timestamp(2000+int(s[:2]),MON[s[2:5]],int(s[5:7]))
k['gdate']=k.kdate.map(kd)
# team pair per kalshi event = the two ticker suffixes
pair=k.groupby('event_ticker').subject.apply(lambda s:frozenset(s.unique()))
k['pair']=k.event_ticker.map(pair)
k=k[k.pair.map(len)==2]
print("kalshi events with a clean 2-team pair:",k.event_ticker.nunique())

p=c[(c.venue=='poly')&(c.series.isin(['nhl','nfl','nba']))].copy()
p['league']=p.series
ex=p.event_ticker.str.extract(r'^(?P<lg>[a-z]+)-(?P<a>[a-z0-9]+)-(?P<b>[a-z0-9]+)-(?P<d>\d{4}-\d{2}-\d{2})$')
p=p.join(ex); p=p[p.d.notna()].copy()
p['gdate']=pd.to_datetime(p.d)
p['ppair']=[frozenset([a.upper(),b.upper()]) for a,b in zip(p.a,p.b)]
print("poly events parsed:",p.event_ticker.nunique())

# candidate join on league + team pair, date within +/- 1 day
kev=k.drop_duplicates('event_ticker')[['event_ticker','league','pair','gdate']]
pev=p.drop_duplicates('event_ticker')[['event_ticker','league','ppair','gdate','a','b']]
pairs=[]
idx=defaultdict(list)
for r in pev.itertuples(): idx[(r.league,r.ppair)].append(r)
hits=0
for r in kev.itertuples():
    for pr in idx.get((r.league,r.pair),[]):
        if abs((pr.gdate-r.gdate).days)<=1:
            pairs.append((r.event_ticker,pr.event_ticker,r.league,r.gdate,pr.a.upper(),pr.b.upper())); hits+=1
mp=pd.DataFrame(pairs,columns=['k_event','p_event','league','gdate','p_first','p_second'])
mp=mp.drop_duplicates('k_event').drop_duplicates('p_event')
print("\nMATCHED EVENTS:",len(mp))
print(mp.league.value_counts().to_string())
print("\nmatch rate: kalshi",f"{100*len(mp)/kev.event_ticker.nunique():.1f}%","| poly",f"{100*len(mp)/pev.event_ticker.nunique():.1f}%")
mp.to_csv('matched_events.csv',index=False)
print("\nsample:"); print(mp.head(8).to_string(index=False))
