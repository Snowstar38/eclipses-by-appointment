"""Eclipse clocks of four solved triples: minutes early or late of every timed eclipse against a straight clock, folded on the outer period, and the three-star solution through them (clocks.png).
Run from the repository root:  python3 reviews/duet-findings/triples/compact/figure.py"""
import sys;sys.argv=['x','none'];from clock import *;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
Z=load(D+'solutions.json');fig,ax=plt.subplots(2,2,figsize=(11,7.4),facecolor='#fcfcfb');INK,MUT='#0b0b0b','#52514e'
for a,(r,b,t) in zip(ax.flat,(('R4141',1,'three red dwarfs, 3.92 d in 88 d'),('R4142',1,'0.7 + 0.7 + 1.1 Msun, 2.57 d in 184 d'),('R4149',1,'0.85 + 0.77 + 0.75 Msun, 6.04 d in 79.7 d'),('R4144',0,'the published one, 3.30 d in 101.6 d'))):
    F=Fit(r);y=np.array(Z[f'{r}:{b}'][1]);F.cal(y);F.oc(y);z=F.line;P2=y[2]
    for d,Q,off,c,lab in((F.p,F.ts(y)[0],0.,'#257de0','deeper eclipse'),(F.s,F.ts(y)[1],F.ph,'#f47230','other eclipse')):
        i=np.argmin(np.abs(Q[:,0]-(F.T1+off*F.Pm)));n=np.arange(len(Q))-i+F.n0;L=lambda k:(F.T1+(k-F.n0+(off if off else 0))*F.Pm)
        base=lambda k:F.Tm+F.Pm*(k+off);ph=lambda t:((t-y[3])/P2+.5)%1-.5;m=(Q[:,0]-base(n))*1440+z[0]+z[1]*(n+off-F.n0);k=(n>=d.cycle.min()-1)&(n<=d.cycle.max()+1);o_=(d.btjd-base(d.cycle))*1440
        k&=np.isin(np.floor((Q[:,0]-y[3])/P2+.5),np.unique(np.floor((d.btjd-y[3])/P2+.5)))
        g=np.floor((Q[:,0]-y[3])/P2+.5)
        for v in np.unique(g[k]): q=k&(g==v);a.plot(ph(Q[q,0])*P2,m[q],color=c,lw=.8,alpha=.35,zorder=1)
        a.scatter(ph(d.btjd)*P2,o_,s=16,color=c,edgecolor='#fcfcfb',lw=.6,zorder=3,label=lab)
    a.set_title(f'{r}: {t}',fontsize=11,color=INK,loc='left');a.axhline(0,color='#c3c2b7',lw=.8,zorder=0);a.grid(axis='y',color='#e1e0d9',lw=.6);a.set_axisbelow(True);a.tick_params(colors=MUT,labelsize=9)
    for s in('top','right'): a.spines[s].set_visible(False)
    for s in('left','bottom'): a.spines[s].set_color('#c3c2b7')
for a in ax[1]: a.set_xlabel("days from the third star's closest approach",color=MUT)
for a in ax[:,0]: a.set_ylabel('minutes late',color=MUT)
ax[0,0].legend(frameon=False,fontsize=9,labelcolor=MUT);fig.suptitle('The third star swings the eclipses once a lap (dots: TESS; lines: the solution)',x=.01,ha='left',fontsize=13,color=INK);fig.tight_layout();fig.savefig(D+'clocks.png',dpi=130)
