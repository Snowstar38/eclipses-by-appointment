"""foretold.png: four eclipse clocks set to sector 98 on Gaia's wide orbits, and the eclipses of 2026 they had not seen.   python3 foretold_figure.py"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H];import photometry as F,foretold as T
from clock import cols,fit
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
L=[H+'../pull/times.csv.gz',H+'times-fainter.csv.gz',H+'times-new.csv.gz'];Z_=T.times(L);d=F.hosts();d=d.sort_values('significance',ascending=False);d=d[~d.index.duplicated()]
fig,ax=plt.subplots(2,2,figsize=(12,6.6),facecolor='#fcfcfb')
for a,(k,nm) in zip(ax.flat,(('R5505',''),('R7664',''),('R5179',''),('R6175',''))):
    r=d.loc[k];R,two=Z_[int(r.tic)];g=np.isfinite(R[:,1:4]).all(1);R,two=R[g],two[g];old=R[:,0]<99;n,t,e=R[:,1],R[:,2],np.maximum(np.hypot(R[:,3],.4/1440),1e-4);T0=t[old][old.sum()//2];n=n-np.round(np.median(n[old]));c=np.polyfit(n[old],(t-T0)[old],1,w=1/e[old]);y=t-T0-np.polyval(c,n);Z=np.c_[np.ones(len(n)),n]
    if two[old].std()>0: Z=np.c_[Z,two]
    m=Z.shape[1];pc=.1592*r.period_days**2/r.period*(1-r.eccentricity**2)**-1.5*1440;el=lambda x:cols(x,r.period,r.t_periastron_btjd,r.eccentricity,np.radians(r.arg_periastron),r.inclination);LQ=el(t);B=None
    for sg in(1,-1):
        for f in(0,.25,.45,.6):
            q=fit(np.c_[Z,sg*LQ[0]][old],(y-LQ[1]*f*pc/1440)[old],e[old])
            if q[1][m]>0 and(B is None or q[0]<B[0]): B=(q[0],q[1],sg,f)
    _,co,sg,f=B;x=np.linspace(min(t)-60,4420,900);l=el(x);swing=(co[m]*sg*l[0]+l[1]*f*pc/1440)*1440;off=np.mean(co[m]*sg*LQ[0][old]+LQ[1][old]*f*pc/1440)*1440;res=(y-Z@co[:m])*1440;yr=lambda v:2019+(v-1484.5)/365.25
    a.plot(yr(x),swing-off,color='#898781',lw=1.4,label="Gaia's orbit, sized on the eclipses to 2025")
    for q,cl,lb in((old,'#2a78d6','eclipses the clock was set on'),(~old,'#d1495b','eclipses of 2026, not used')):
        S=[(yr(t[u].mean()),np.average(res[u],weights=e[u]**-2)-off) for s in np.unique(R[q,0]) for u in [q&(R[:,0]==s)]];a.plot(*np.array(S).T,'o',color=cl,ms=6.5,mec='#fcfcfb',mew=.8,label=lb)
    a.set_title(f'{k}: {r.period_days:.2f} d pair in a {r.period/365.25:.1f}-yr orbit',loc='left',fontsize=11);a.set_facecolor('#fcfcfb');a.grid(axis='y',color='#e4e3df',lw=.7);a.set_axisbelow(True);[a.spines[w].set_visible(False) for w in('top','right','left')];a.tick_params(length=0)
for a in ax[:,0]: a.set_ylabel('minutes late')
h,l=ax[0,0].get_legend_handles_labels();fig.legend(h,l,loc='upper center',ncol=3,frameon=False);fig.tight_layout(rect=(0,0,1,.95));fig.savefig(H+'foretold.png',dpi=100)
