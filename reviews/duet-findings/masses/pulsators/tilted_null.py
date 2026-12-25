"""Does the search of tilted_wide.py make orbit-locked pairs out of steady pulsations? Every star of tilted_known.py again, its own times, eclipses and noise, but its pulsation replaced by eight steady sine waves (11-60 c/d,
0.3-3 ppt, random phases, the same in all sectors) multiplied onto its folded light curve; then the same steps, eclipse cuts and fold removal included.   Run from the repository root:
python3 reviews/duet-findings/masses/pulsators/tilted_null.py > reviews/duet-findings/masses/pulsators/tilted-null-output.txt   (cached light curves; 1-2 min)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H];import glob,tilted_wide as W;from tilted_wide import *
real=W.raw
def run(a):
    tic,P=a;g=np.random.default_rng(int(tic));F=g.uniform(11,60,8);A=10**g.uniform(-3.5,-2.5,8);O=g.uniform(0,2*np.pi,8);S=sorted({int(os.path.basename(p).split('_')[1]) for p in glob.glob(os.path.join(qlp.CACHE,f'{tic:016d}_*'))});S=[s for s in S if s>=27][-12:]
    def fake(t_,s):
        x=real(t_,s)
        if x is None: return None
        t,f,dt=x;b=((t/P)%1*100).astype(int);m=np.array([np.median(f[b==k]) if (b==k).sum()>3 else np.nan for k in range(100)]);k=np.isfinite(m);c=np.interp((t/P)%1,(np.where(k)[0]+.5)/100,m[k],period=1);sd=1.4826*np.median(np.abs(np.diff(f)))/2**.5
        return t,c*(1+(A[:,None]*np.sin(2*np.pi*F[:,None]*t+O[:,None])).sum(0))+g.normal(0,sd,len(t)),dt
    W.raw=fake
    try: return job((tic,P,S,(1,))) or []
    except Exception: return []
if __name__=='__main__':
    p_=pd.read_csv(os.path.join(H,'tilted-known-periods.csv')).query("status=='searched' and P>0.45")
    with Pool(4) as p: R=p.map(run,list(zip(p_.tic,p_.P)),chunksize=2)
    z=pd.DataFrame([o for r in R for o in r],columns='tic P0 P T0 rms_d range d2 kf f1 f2 A1 A2 n n_sec phase_deg scatter_deg sectors'.split());z['ratio']=np.minimum(z.A1,z.A2)/np.maximum(z.A1,z.A2)
    ok=(z.n>=2)&(z.n>=.6*z.n_sec)&(z.f1>11);l=ok&(z.scatter_deg<20)&(abs(np.sin(np.radians(z.phase_deg)))<.5);print(len(p_),'stars with steady pulsations;',ok.sum(),'recurring pairs 2 f_orb apart;',l.sum(),'locked, in',z[l].tic.nunique(),'stars');print(z[l][['tic','P','f1','f2','A1','A2','n','n_sec','phase_deg','scatter_deg','ratio']].round(3).to_string(index=False))
