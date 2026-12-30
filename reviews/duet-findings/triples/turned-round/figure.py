"""turned-round.png: the second eclipse's slide in four pairs, and what gravity makes of it (run.py figure)"""
import run as R
from stars import *
def slide(k,n,grid):
    """minutes by which the second eclipse trails its place between first ones; two stars or three"""
    F,p=(R.two(k) if n=='two' else R.three(k,n));P=pd.read_csv(H+'drift.csv').set_index('tic').P[R.TIC[k]]
    if n=='two':
        e,w0,wd=np.hypot(p[2],p[3]),np.arctan2(p[3],p[2]),p[4]/365.25;nn=2*np.pi/p[0]-wd;M=lambda nu:(lambda E:E-e*np.sin(E))(2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2)));w=w0+wd*(grid-F.Tr);return (((M(1.5*np.pi-w)-M(.5*np.pi-w))%(2*np.pi))/nn-.5*p[0])*1440
    F.tM=max(F.tM,grid.max()+12);F.tm=min(F.tm,grid.min()-12);X,V,t0,h,a=F.orbit(p);c,d=conj(X,V,t0,h,0),conj(X,V,t0,h,1);j=np.searchsorted(c,d);u=(j>0)&(j<len(c));return np.interp(grid,d[u],(d[u]-.5*(c[j[u]]+c[j[u]-1]))*1440)
def main():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    T=times();dr=pd.read_csv(H+'drift.csv').set_index('tic');B,O,G='#2a78d6','#c2410c','#8a8a8a';fig,ax=plt.subplots(2,2,figsize=(11.5,7.6));yr=lambda t:2014.94+t/365.25
    for a,(k,ttl,L) in zip(ax.flat,(('R5383','R5383: turned forward by its own tides',[('two',B,'once round in 217 years','-')]),('R5417','R5417: turned backward, against its tides',[('against',O,'third star goes against the pair','-'),('with',B,'third star goes with it','--')]),('R5677','R5677: 2026 left out of the fits',[('with',B,'third star goes with the pair','-'),('against',O,'goes against it','--')]),('R7063','R7063: 2026 left out of the fits',[('with',B,'third star leans 37°','-'),('across',O,'leans 86°','--')]))):
        t=R.TIC[k];d=seconds(T[T.tic==t],dr.P[t]);d=d[d[:,3]<12];g=np.linspace(d[:,1].min()-30,d[:,1].max()+30,900);P=dr.P[t];m=None
        for n,c,l,ls in L:
            y=slide(k,n,g);x=np.interp(d[:,1],g,y);w=1/np.hypot(d[:,3],1)**2;old=d[:,0]<99
            if m is None: m=(w*(d[:,2]-x))[old].sum()/w[old].sum();z=(w*x)[old].sum()/w[old].sum()
            s=(w*(d[:,2]-x))[old].sum()/w[old].sum();a.plot(yr(g),y+s-z-m,color=c,lw=1.5,ls=ls,label=l)
        a.errorbar(yr(d[old,1]),d[old,2]-z-m,d[old,3],fmt='o',color='#222',ms=5,lw=1.1)
        if (~old).any(): a.errorbar(yr(d[~old,1]),d[~old,2]-z-m,d[~old,3],fmt='o',mfc='white',color='#222',ms=6,lw=1.1,label='2026')
        a.set_title(ttl,loc='left',fontsize=11);a.spines[['top','right']].set_visible(False);a.legend(frameon=False,fontsize=9);a.set_ylabel('second eclipse late, minutes')
    fig.tight_layout();fig.savefig(D9+'turned-round.png',dpi=110)
