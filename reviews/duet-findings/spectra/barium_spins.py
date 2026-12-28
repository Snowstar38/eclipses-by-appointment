"""Do the barium dwarfs spin fast?  Star-spot waves (0.3-13 d) in TESS's QLP light, sector by sector, of the barium dwarfs and of 1,500 ordinary stars of the same DESI sample.
A wave counts when the strongest peak holds over a quarter of the sector's variance, in two sectors at least, at periods within 8% (or a factor of two).
After barium_galex.py's sample is written to $GP/sample.pkl:  faint-giants/pairs/tic.py, sectors.py, fetch.py (GP=~/.cache/duet-ba), then
python3 reviews/duet-findings/spectra/barium_spins.py > reviews/duet-findings/spectra/barium-spins-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import fisher_exact
W=os.path.expanduser(os.environ.get('GP','~/.cache/duet-ba'))+'/';H=os.path.dirname(os.path.abspath(__file__));F=np.arange(1/13.,3.3,.004)
def ls(t,y,f):
    a=2*np.pi*np.outer(f,t);c,s=np.cos(a),np.sin(a);y=y-y.mean();n=len(t);C=c.mean(1);S=s.mean(1);yc=c@y/n;ys=s@y/n;cc=(c*c).mean(1)-C*C;ss=1-(c*c).mean(1)-S*S;cs=(c*s).mean(1)-C*S;d=cc*ss-cs*cs
    return (ss*yc**2+cc*ys**2-2*cs*yc*ys)/d/np.mean(y*y)
def one(i,s,t,f):
    b=np.floor(t*8).astype(int);u,k=np.unique(b,return_index=True);sp=np.r_[k,len(t)];tt=np.array([t[a:c].mean() for a,c in zip(sp[:-1],sp[1:])]);yy=np.array([np.median(f[a:c]) for a,c in zip(sp[:-1],sp[1:])]);g=np.r_[0,np.flatnonzero(np.diff(tt)>.8)+1,len(tt)];T=[];Y=[]
    for a,c in zip(g[:-1],g[1:]):
        q,z=tt[a:c],yy[a:c]
        if len(q)<30: continue
        m=(q>q[0]+.5)&(q<q[-1]-.4)&np.isfinite(z);q,z=q[m],z[m]
        if len(q)<20 or not np.median(z)>0: continue
        z=z/np.median(z)-1;p=np.polyfit(q-q.mean(),z,1);r=z-np.polyval(p,q-q.mean());w=np.abs(r)<5*1.4826*np.median(np.abs(r))+1e-9;T.append(q[w]);Y.append(r[w])
    if not T: return None
    T=np.concatenate(T);Y=np.concatenate(Y)
    if len(T)<80: return None
    L=ls(T,Y,F);j=int(np.argmax(L));return i,s,1/F[j],L[j],np.std(Y)*1e3*np.sqrt(2*L[j]),1.4826*np.median(np.abs(np.diff(Y)))/2**.5*1e3
def shard(fn):
    d=np.load(fn);e=np.r_[0,np.cumsum(d['n'])];return [r for j in range(len(d['id'])) for r in[one(int(d['id'][j]),int(d['s'][j]),d['t'][e[j]:e[j+1]],d['f'][e[j]:e[j+1]].astype(float))] if r]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as p: R=pd.DataFrame([r for x in p.map(shard,sorted(glob.glob(W+'lc/0*.npz'))) for r in x],columns='source_id sector P power amp noise'.split())
    S=pd.read_pickle(W+'sample.pkl').set_index('source_id');O=[]
    for i,g in R.groupby('source_id'):
        k=g[g.power>.25];best=(0,np.nan)
        for P in k.P:
            m=[(abs(np.log(k.P/P/h))<.08) for h in(1,2,.5)];n=(m[0]|m[1]|m[2]).sum()
            if n>best[0] or (n==best[0] and P>best[1]): best=(n,P)
        O.append((i,len(g),best[0],best[1],g.amp.median(),g.noise.median()))
    O=pd.DataFrame(O,columns='source_id sectors agree P amp noise'.split()).set_index('source_id').join(S[['set','g','teff','logg','feh','vsini','ba']]);O=O[O.sectors>1];O['wave']=(O.agree>1)&(O.agree>=.5*O.sectors)
    print('stars with two sectors or more, a steady wave under 13 d, under 6 d, median amplitude (ppt)')
    for k,g in O.groupby('set'): print(f'   {k:9s} {len(g):4d}  {g.wave.sum():3d} = {100*g.wave.mean():.1f}%   {(g.wave&(g.P<6)).sum():3d} = {100*(g.wave&(g.P<6)).mean():.1f}%   {g[g.wave].amp.median():.2f}   Teff {g.teff.median():.0f}  G {g.g.median():.1f}  vsini {g.vsini.median():.1f}')
    b=O[O['set']=='barium']
    for k in('wobbling','single'):
        c=O[O['set']==k];print('   barium against',k,'under 6 d: Fisher p %.2g'%fisher_exact([[(b.wave&(b.P<6)).sum(),(~(b.wave&(b.P<6))).sum()],[(c.wave&(c.P<6)).sum(),(~(c.wave&(c.P<6))).sum()]])[1])
    print(b[b.wave].sort_values('P').round(2).to_string());O.round(4).reset_index().to_csv(W+'spins.csv',index=False)
