import pandas as pd, numpy as np, re, unicodedata
c=pd.read_csv('captures.csv',low_memory=False)
MON={'JAN':1,'FEB':2,'MAR':3,'APR':4,'MAY':5,'JUN':6,'JUL':7,'AUG':8,'SEP':9,'OCT':10,'NOV':11,'DEC':12}

def norm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode()
    return re.sub(r'[^a-z ]','',s.lower()).strip()
def toks(s):
    STOP={'wins','jr','sr','ii','iii','da','de','dos','van','do'}
    return {t for t in norm(s).split() if len(t)>2 and t not in STOP}

k=c[(c.venue=='kalshi')&(c.series=='KXUFCFIGHT')].copy()
k['kdate']=k.event_ticker.str.extract(r'-(\d{2}[A-Z]{3}\d{2})')[0]
k['gdate']=k.kdate.map(lambda s: pd.Timestamp(2000+int(s[:2]),MON[s[2:5]],int(s[5:7])) if isinstance(s,str) else pd.NaT)
kev=k.drop_duplicates('ticker').groupby('event_ticker').agg(
    gdate=('gdate','first'), titles=('title',list), tickers=('ticker',list))
kev=kev[kev.titles.map(len)==2]
kev['names']=kev.titles.map(lambda ts:[toks(t) for t in ts])
print("kalshi ufc events with 2 sides:",len(kev))

p=c[(c.venue=='poly')&(c.series=='ufc')].copy()
ex=p.event_ticker.str.extract(r'^ufc-(?P<a>[a-z0-9]+)-(?P<b>[a-z0-9]+)-(?P<d>\d{4}-\d{2}-\d{2})$')
p=p.join(ex); p=p[p.d.notna()]
p['gdate']=pd.to_datetime(p.d)
def fighters(title):
    t=re.sub(r'\s*\([^)]*\)\s*$','',str(title))      # drop "(Bantamweight, Main Card)"
    t=t.split(':',1)[-1]                              # drop "UFC Fight Night:"
    parts=re.split(r'\s+vs\.?\s+',t)
    return [toks(x) for x in parts] if len(parts)==2 else None
pev=p.drop_duplicates('event_ticker')[['event_ticker','gdate','title']].copy()
pev['names']=pev.title.map(fighters)
pev=pev[pev.names.notna()]
print("poly ufc events parsed:",len(pev))

rows=[]
for pr in pev.itertuples():
    for kr in kev.itertuples():
        if abs((pr.gdate-kr.gdate).days)>1: continue
        # each poly fighter must share a surname token with a distinct kalshi side
        a,b=pr.names; x,y=kr.names
        hit_ax=bool(a&x); hit_by=bool(b&y); hit_ay=bool(a&y); hit_bx=bool(b&x)
        if (hit_ax and hit_by) or (hit_ay and hit_bx):
            first_is = kr.tickers[0] if hit_ax else kr.tickers[1]
            rows.append((kr.Index,pr.event_ticker,pr.gdate,first_is,
                         ' / '.join(kr.titles), pr.title[:60]))
            break
m=pd.DataFrame(rows,columns=['k_event','p_event','gdate','k_ticker_for_poly_yes','k_titles','p_title'])
m=m.drop_duplicates('k_event').drop_duplicates('p_event')
print("\nUFC MATCHED EVENTS:",len(m))
print(f"  = {100*len(m)/len(pev):.1f}% of parseable poly ufc events")
m.to_csv('matched_ufc.csv',index=False)
print(m[['gdate','k_titles','p_title']].head(10).to_string(index=False))
