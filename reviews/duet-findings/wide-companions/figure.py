"""Share of eclipsing pairs with a wide companion against eclipse period, and of matched field stars (wide-companions.svg)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rates import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
t,p,c=load(); t=t[t.skip==0]; t['crowd']=t.crowd.fillna(0); T=t[(t.parallax>1)&(t.crowd<=3)]; Q=p[(p.parallax>1)&(p.crowd<=3)&(p.s_au>1000)&(p.s_au<3e4)]
E=[.3,1.5,2.2,3,4,5.5,8,12,20,40,400]; X=[];R=[];F=[]
for a,b in zip(E,E[1:]):
    x=T[(T.P>=a)&(T.P<b)]; y=Q[Q.row.isin(x.row)]; k,n,f,e=rate(x,y,pd.Series(True,index=y.index)); X.append(x[x.kind=='row'].P.median()); R.append((100*k/n,100*np.sqrt(k*(1-k/n))/n)); F.append((100*f,100*e))
    print(f'{a}-{b} d {k}/{n} {100*k/n:.1f} +- {100*np.sqrt(k*(1-k/n))/n:.1f}  field {100*f:.1f} +- {100*e:.1f}')
R=np.array(R);F=np.array(F); g,ax=plt.subplots(figsize=(6.4,3.8))
ax.fill_between(X,F[:,0]-F[:,1],F[:,0]+F[:,1],color='#9aa3ad',alpha=.45,lw=0); ax.plot(X,F[:,0],color='#5d6770',lw=1.5); ax.errorbar(X,R[:,0],R[:,1],fmt='o',color='#1f5fa8',ms=6,lw=1.5)
ax.annotate('eclipsing pairs',(X[1],R[1,0]),xytext=(8,8),textcoords='offset points',color='#1f5fa8'); ax.annotate('field stars like them',(X[-2],F[-2,0]),xytext=(-30,10),textcoords='offset points',color='#5d6770')
ax.set_xscale('log'); ax.set_xticks([1,2,5,10,20,50]); ax.set_xticklabels(['1','2','5','10','20','50']); ax.minorticks_off(); ax.set_ylim(0); ax.set_xlabel('eclipse period (days)'); ax.set_ylabel('share with a companion\nat 1,000–30,000 au (%)')
for s in ('top','right'): ax.spines[s].set_visible(False)
g.tight_layout(); g.savefig(os.path.join(HERE,'wide-companions.svg')); g.savefig('/tmp/wide.png',dpi=110)
