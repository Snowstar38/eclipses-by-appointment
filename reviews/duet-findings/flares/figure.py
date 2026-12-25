"""Flare phases in eclipsing stars and six of the largest flares in the catalogue. Run from the repository root: python3 reviews/duet-findings/flares/figure.py   (writes flares.svg; network for six light curves)"""
import matplotlib;matplotlib.use('Agg');import os,sys,numpy as np,pandas as pd,matplotlib.pyplot as plt,detect as D_
H=D_.H;F=pd.read_csv(os.path.join(H,'flares.csv'));fig,ax=plt.subplots(2,4,figsize=(13,6));a=ax[0,0];b=np.linspace(0,1,25);h=np.histogram(F.phase,b)[0].astype(float);c=(b[1:]+b[:-1])/2;q=np.minimum(c%.5,.5-c%.5);k=q>.1
a.bar(c[k],h[k],1/24*.9,color='#4a7ab5');a.axhline(h[k].mean(),color='k',lw=.8);ph=np.linspace(0,1,1000);v=sum(np.clip(np.cos(2*np.pi*ph+np.radians(d+o)),0,None)**2.29 for d in np.random.default_rng(1).normal(0,20,300) for o in(0,180));m=np.minimum(ph%.5,.5-ph%.5)>.08
a.plot(ph,np.where(m,v/v[m].mean()*h[k].mean(),np.nan),color='#c4572e',lw=1.5);a.set_title(f'{len(F)} flares by orbital phase\n(red: all on the line of centres)',fontsize=9);a.set_xlabel('phase from the deeper eclipse');a.set_ylabel('flares')
T=F[F.row.fillna('')!=''].sort_values('amp_ppt',ascending=False).drop_duplicates('row');T=T[(T.cadence_s==200)&(T.minutes>15)].head(7)
for x,r in zip(ax.ravel()[1:],T.itertuples()):
    t,f,*_=D_.load(D_.get(r.tic,r.s));k=np.abs(t-r.btjd)<.2;x.plot((t[k]-r.btjd)*24,f[k]/np.median(f[k]),'k.-',ms=3,lw=.6);x.set_title(f'{r.row}, sector {r.s}, phase {r.phase:.2f}',fontsize=9);x.set_xlabel('hours')
plt.tight_layout();plt.savefig(os.path.join(H,'flares.svg'));plt.savefig('/tmp/flares.png',dpi=80)
