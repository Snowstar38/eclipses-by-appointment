"""edge-on.png: seen against due.  python3 reviews/duet-findings/edge-on/figure.py"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import pandas as pd,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__))+'/';b=pd.read_csv(H+'outcomes.csv.gz');b=b[b.solution_type=='AstroSpectroSB1'];b['due']=b.pe*b.cov2;b['ecl']=b.outcome=='repeats'
f,a=plt.subplots(1,2,figsize=(11,4.4),facecolor='#fcfcfb');I='#0b0b0b'
def pts(x,B,c,q,lab,dx=1.):
    for u,v in zip(B[:-1],B[1:]):
        k=(q[c]>=u)&(q[c]<v);d,s=q.due[k].sum(),q.ecl[k].sum()
        if d<4: continue
        x.errorbar(np.sqrt(u*v)*dx,s/d,yerr=np.sqrt(max(s,1))/d,fmt='o',ms=8,color=lab[1],label=lab[0] if u==B[0] else None,lw=2)
pts(a[0],[5,10,15,20,30,50,200],'significance',b,('all','#2a78d6'));a[0].set_xlabel('significance of Gaia\'s orbit');a[0].set_title('Stars that eclipse, over stars Gaia says should',loc='left',fontsize=11)
q=b[(b.period<100)&(b.logg>3.8)];pts(a[1],[10,15,25,50,100],'period',q[q.eccentricity>.15],('stretched orbits (e > 0.15)','#2a78d6'),.97);pts(a[1],[10,15,25,50,100],'period',q[q.eccentricity<.1],('round orbits (e < 0.1)','#eb6834'),1.03);a[1].set_xlabel('period (days)');a[1].set_title('Round orbits come up short, the longer the more',loc='left',fontsize=11);a[1].legend(frameon=False,fontsize=9,loc='lower left')
for x in a:
    x.set_xscale('log');x.axhline(1,color='#898781',lw=1);x.set_ylim(0,1.45);x.set_ylabel('seen / due');x.set_facecolor('#fcfcfb');x.grid(axis='y',color='#e1e0d9',lw=.6);[x.spines[s].set_visible(False) for s in('top','right')];x.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter('%g'));x.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
a[0].set_xticks([7,12,17,24,39,100]);a[1].set_xticks([12,19,35,70]);plt.tight_layout();plt.savefig(H+'edge-on.png',dpi=110)
