"""albedo.svg: the extra light at the far side of the orbit against what a companion that gave all of it back would show (medians in bins; hosts over 6,200 K, depths.py's sample).
Run from the repository root:  python3 reviews/duet-findings/masses/albedo/figure.py"""
import os,numpy as np,matplotlib;matplotlib.use('Agg');matplotlib.rcParams['svg.hashsalt']='duet';import matplotlib.pyplot as plt,depths as D
g=D.sample();g=g[(g.Teff>6200)&(-g.p4>40)];x=-g.p4;y=-g.y;n=-g.c1a;f,a=plt.subplots(figsize=(5.4,4))
for lo,hi in((40,120),(120,220),(220,350),(350,520),(520,750),(750,1100),(1100,2200)):
    q=(x>=lo)&(x<hi);m=lambda v:(np.median(v[q]),1.2533*1.4826*np.median(np.abs(v[q]-np.median(v[q])))/q.sum()**.5);u,e=m(y);a.errorbar(x[q].median(),u,e,fmt='o',color='#2a78d6',ms=5,label='at the orbital period' if lo==40 else None);u,e=m(n);a.errorbar(x[q].median(),u,e,fmt='s',color='#b9b7ad',ms=4,label='at 0.83 of it (nothing expected)' if lo==40 else None);print(lo,hi,q.sum(),np.round(m(y)),np.round(m(n)))
t=np.array([0,1500])
for A,c in((1,'#898781'),(.5,'#898781'),(.38,'#2a78d6')): a.plot(t,A*t,color=c,lw=1);a.text(min(1500,820/A)+10,min(1500*A,820)-(0 if A<1 else 10),{1:'all returned',.5:'half',.38:'0.38'}[A],fontsize=8,color=c,va='center')
a.set_xlim(0,1720);a.set_ylim(-90,860);a.axhline(0,color='#c3c2b7',lw=.8);a.set_xlabel('predicted if every companion returned all the light it catches (ppm)');a.set_ylabel('measured (ppm)');a.legend(frameon=False,fontsize=8,loc='upper left');a.spines[['top','right']].set_visible(False)
f.savefig(os.path.join(D.H,'albedo.svg'),bbox_inches='tight',metadata=dict(Date=None));f.savefig('/tmp/alb.png',dpi=110,bbox_inches='tight')
