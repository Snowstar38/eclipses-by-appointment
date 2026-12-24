"""Six catalogue heartbeats: QLP light by orbital phase from periastron (medians in 80 bins, eclipses cut out) and the tide predicted from Gaia's orbit (line, nothing fitted). Writes heartbeats.png.
Run from the repository root after tides.py:  python3 reviews/duet-findings/heartbeats/catalogue/figure.py"""
import sys;sys.argv=['x']
import os,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
import tides as T
Q=T.q.set_index('row_id');fig,ax=plt.subplots(2,3,figsize=(13,6.4),sharex=True)
for a,(rid,skip) in zip(ax.ravel(),(('R582',(15,75)),('R344',(11,)),('R543',()),('R3202',(16,)),('R3411',()),('R121',()))):
    r=Q.loc[rid];e,w=r.e,np.radians(r.w);nuc=(np.pi/2 if r.side=='A' else 1.5*np.pi)-w;Mc=T.mean_at((nuc+np.pi)%(2*np.pi)-np.pi,e);X,Y=[],[]
    for s,t,f in T.lcs(int(r.tic)):
        if s in skip: continue
        M=2*np.pi*(t-r.T0)/r.P+Mc;td,_,_,u,sep=T.shapes(M,r);z=np.abs(np.cos(u))*sep*r.aR;seg=np.r_[0,np.cumsum(np.diff(t)>.5)]
        for k in np.unique(seg):
            j=(seg==k)&(z>2.2)
            if j.sum()>60: y=f[j]-np.polyval(np.polyfit(t[j],f[j]-td[j]*1e-6,1),t[j]);X.append((M[j]/2/np.pi+.5)%1-.5);Y.append(y*1e3)
    x,y=np.concatenate(X),np.concatenate(Y);b=np.floor((x+.5)*80);c=[k for k in np.unique(b) if (b==k).sum()>5];m=[np.median(y[b==k]) for k in c];er=[1.86*np.median(np.abs(y[b==k]-np.median(y[b==k])))/np.sqrt((b==k).sum()) for k in c];g=[k for k in range(len(c)) if (b==c[k]).sum()>15];c,m,er=[[v[k] for k in g] for v in(c,m,er)]
    p=np.linspace(-np.pi,np.pi,600);a.plot(p/2/np.pi,T.shapes(p,r)[0]/1e3,color='#c2571a',lw=1.6,label="predicted from Gaia's orbit");a.errorbar((np.array(c)+.5)/80-.5,m,er,fmt='o',ms=3,color='#24507a',lw=.8,label='TESS')
    h=np.percentile(m,[2,98]);a.set_ylim(min(h[0],-abs(T.shapes(p,r)[0]).max()/1e3)*1.3,max(h[1],T.shapes(p,r)[0].max()/1e3)*1.35);a.set_title(f'{rid}: {r.P:.2f} d, e {e:.2f}',fontsize=10,loc='left');a.spines[['top','right']].set_visible(False)
ax[0,0].legend(frameon=False,fontsize=8);[a.set_xlabel('orbital phase from periastron') for a in ax[1]];[a.set_ylabel('light (ppt)') for a in ax[:,0]];plt.tight_layout();plt.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)),'heartbeats.png'),dpi=80)
