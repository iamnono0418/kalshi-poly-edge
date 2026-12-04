import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'figure.dpi':130,'font.size':9,'axes.grid':True,'grid.alpha':.25,
                     'axes.spines.top':False,'axes.spines.right':False})
INK='#1f3864'; WARM='#c1440e'; GREY='#8a8a8a'
OUT='figures/'

p=pd.read_csv('pre_event.csv',low_memory=False)
p['spread']=p.yes_ask-p.yes_bid
p['vol']=pd.to_numeric(p.volume,errors='coerce').fillna(0)
p['truemid']=(p.yes_bid+p.yes_ask)/2

# Figs 2-3 are the Finding-2 result and MUST use the same population as the
# 50-60% calibration bucket the prose quotes. Figs computed on the full frame
# silently disagreed with the README table once (the "505" bug, 2026-12-03).
BAND=p[(p.fair_yes>0.5)&(p.fair_yes<=0.6)].copy()
BAND_LBL='928 markets priced 50–60¢ (de-vigged)'
if len(BAND)!=928:
    print(f'WARNING: band is {len(BAND)}, not the 928 the README quotes. '
          f'Expected on new data; if this is the shipped snapshot, something drifted.')

# ---------- FIG 1: reliability curve ----------
b=np.array([0,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,.95,1.0])
p['bk']=pd.cut(p.fair_yes,b,include_lowest=True)
g=p.groupby('bk',observed=True).agg(n=('won','size'),px=('fair_yes','mean'),act=('won','mean'))
g['se']=np.sqrt(g.px*(1-g.px)/g.n)
fig,ax=plt.subplots(figsize=(5.2,5))
ax.plot([0,1],[0,1],'--',color=GREY,lw=1,label='perfect calibration')
ax.errorbar(g.px,g.act,yerr=1.96*g.se,fmt='o-',color=INK,ms=5,lw=1.4,capsize=3,label='Kalshi, pre-event')
for x,y,n in zip(g.px,g.act,g.n):
    ax.annotate(f'{n}',(x,y),textcoords='offset points',xytext=(6,-9),fontsize=6,color=GREY)
ax.set_xlabel('de-vigged price (implied probability)'); ax.set_ylabel('realised win rate')
brier=((p.fair_yes-p.won)**2).mean()
ax.set_title(f'Kalshi sports markets are broadly calibrated\nn={len(p):,} markets · Brier {brier:.4f} (coin flip = 0.25)',loc='left',fontsize=9.5)
ax.legend(frameon=False,fontsize=8); ax.set_xlim(0,1); ax.set_ylim(0,1)
fig.tight_layout(); fig.savefig(OUT+'01_reliability_curve.png'); plt.close()

# ---------- FIG 2: taker vs maker PnL by spread band ----------
BAND['mk_buy']=BAND.won-(BAND.yes_bid+0.01).clip(0.01,0.99)
BAND['tk_buy']=BAND.won-BAND.yes_ask
bands=[(0,0.02,'≤2pt'),(0.02,0.06,'2–6pt'),(0.06,0.15,'6–15pt'),(0.15,1.0,'>15pt')]
labs=[];tk=[];mk=[];tke=[];mke=[];ns=[]
for lo,hi,lab in bands:
    d=BAND[(BAND.spread>=lo)&(BAND.spread<hi)]
    labs.append(lab); ns.append(len(d))
    tk.append(d.tk_buy.mean()*100); tke.append(1.96*100*d.tk_buy.std()/np.sqrt(len(d)))
    mk.append(d.mk_buy.mean()*100); mke.append(1.96*100*d.mk_buy.std()/np.sqrt(len(d)))
assert sum(ns)==len(BAND), f'strata sum {sum(ns)} != parent bucket {len(BAND)}'
x=np.arange(len(labs)); w=0.38
fig,ax=plt.subplots(figsize=(6.2,4.1))
ax.bar(x-w/2,tk,w,yerr=tke,capsize=3,color=WARM,label='TAKE — buy at the ask')
ax.bar(x+w/2,mk,w,yerr=mke,capsize=3,color=INK,label='MAKE — resting bid 1¢ inside')
ax.axhline(0,color='k',lw=.8)
ax.set_xticks(x); ax.set_xticklabels([f'{l}\nn={n:,}' for l,n in zip(labs,ns)])
ax.set_ylabel('¢ per contract'); ax.set_xlabel('quoted bid–ask spread')
ax.set_title(f'Both sides of the trade, by spread\nthe apparent maker edge in wide books is not real — see fig. 3\n{BAND_LBL}',loc='left',fontsize=9.5)
ax.legend(frameon=False,fontsize=8)
fig.tight_layout(); fig.savefig(OUT+'02_taker_vs_maker.png'); plt.close()

# ---------- FIG 3: volume vs spread -- the chart that kills it ----------
med=[];zero=[]
for lo,hi,lab in bands:
    d=BAND[(BAND.spread>=lo)&(BAND.spread<hi)]
    med.append(max(d.vol.median(),0.1)); zero.append(100*(d.vol==0).mean())
fig,(a1,a2)=plt.subplots(1,2,figsize=(8.4,3.9))
a1.bar(labs,med,color=INK); a1.set_yscale('log')
a1.set_ylabel('median contracts traded (log)'); a1.set_xlabel('spread')
a1.set_title('Median volume collapses with spread',loc='left',fontsize=9)
# a log axis cannot draw zero; med[] floors it at 0.1. Say so on the bar.
for i,(lo,hi,lab) in enumerate(bands):
    tv=BAND[(BAND.spread>=lo)&(BAND.spread<hi)].vol.median()
    a1.annotate('median = 0\n(log axis floor)' if tv==0 else f'{tv:,.0f}',
                (i,med[i]),ha='center',va='bottom',fontsize=7,
                color=WARM if tv==0 else GREY)
a2.bar(labs,zero,color=WARM); a2.set_ylabel('% of markets that NEVER traded')
a2.set_xlabel('spread'); a2.set_ylim(0,100)
a2.set_title(f'{zero[-1]:.1f}% of wide-book markets never printed a trade',loc='left',fontsize=9)
for i,v in enumerate(zero): a2.annotate(f'{v:.0f}%',(i,v),ha='center',va='bottom',fontsize=8)
fig.suptitle(f'Why the wide-book "edge" is fictional: there is no counterparty  ·  {BAND_LBL}',fontsize=9.5,x=.01,ha='left')
fig.tight_layout(); fig.savefig(OUT+'03_volume_vs_spread.png'); plt.close()

# ---------- FIG 4: cross-venue gap vs cost of crossing ----------
d=pd.read_csv('xvenue_all.csv',low_memory=False)   # UFC-inclusive: 28,519 obs / 527 events, matches the README
d['k_spread']=d.yes_ask_k-d.yes_bid_k; d['p_spread']=d.yes_ask_p-d.yes_bid_p
d['mid_gap']=(d.fair_yes_k-d.fair_yes_p).abs()
d['cost']=(d.k_spread+d.p_spread)
d['exec']=d[['yes_bid_p','yes_bid_k']].values.max(1)-d[['yes_ask_k','yes_ask_p']].values.min(1)
d['best']=np.maximum(d.yes_bid_p-d.yes_ask_k, d.yes_bid_k-d.yes_ask_p)
fig,(a1,a2)=plt.subplots(1,2,figsize=(8.6,3.9))
a1.hist(d.mid_gap*100,bins=np.arange(0,6.1,.25),color=INK,alpha=.85,label='|midpoint gap| between venues')
a1.axvline(d.cost.median()*100,color=WARM,lw=2,ls='--',label=f'median cost to cross both books ({d.cost.median()*100:.1f}¢)')
a1.set_xlabel('cents'); a1.set_ylabel('observations'); a1.set_xlim(0,6)
a1.set_title(f'Venues disagree by a median {d.mid_gap.median()*100:.2f}¢…',loc='left',fontsize=9)
a1.legend(frameon=False,fontsize=7.5)
a2.hist(d.best*100,bins=np.arange(-8,4.1,.5),color=GREY,alpha=.9)
a2.axvline(0,color='k',lw=1)
a2.axvline(d.best.median()*100,color=WARM,lw=2,ls='--',label=f'median {d.best.median()*100:+.1f}¢')
a2.set_xlabel('¢ per contract, executable'); a2.set_ylabel('observations')
a2.set_title(f'…and only {100*(d.best>0.02).mean():.2f}% of gaps clear 2¢',loc='left',fontsize=9)
a2.legend(frameon=False,fontsize=7.5)
fig.suptitle(f'Cross-venue arbitrage does not survive the spread — {len(d):,} simultaneous observations, {d.k_event.nunique()} games',fontsize=9.5,x=.01,ha='left')
fig.tight_layout(); fig.savefig(OUT+'04_cross_venue.png'); plt.close()
print("figures written:")
import os
for f in sorted(os.listdir(OUT)): print("  ",f, os.path.getsize(OUT+f)//1024,"KB")
