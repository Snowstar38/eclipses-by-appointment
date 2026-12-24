"""R3244 (TIC 234331676): do the third star's own eclipses show in TESS, and does the solution that never used them predict them?
Blind part: the joint three-body solution (r3244-joint-leaveout.json, all pairs) and 60 draws of its posterior (r3244-posterior-chain.npz) are integrated over TESS's coverage, and every passage of the third star
in front of or behind the pair's primary is listed with its time and sky separation in primary radii (R1 0.0841 of the pair's orbit), next to whether QLP light exists then and how deep it dips.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_transits.py > reviews/duet-findings/triples/r3244-transits-output.txt"""
import os,sys,json,math,glob,warnings,numpy as np
warnings.filterwarnings('ignore');os.environ['OMP_NUM_THREADS']='1';HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE,os.path.join(HERE,'..','long-orbits')]
import r3244_posterior as RP,qlp
from multiprocessing import Pool
from astropy.io import fits
N=RP.N;B=N.model.__globals__;R1A=.08410742;C=B['C'];SECS=(1,2,28,29,68,69,95,96)
def passages(q,t0=1320,t1=4640,step=.1):
    """third star minus primary on the sky: local minima of the separation; (time as seen, sep/R1, in front?, relative speed R1/d)"""
    RP.setm(q[12]);O=[]
    for d in (-1,1):
        sim=B['build'](list(q[:12]));sim.dt=.01*d;T=np.arange(2800,t0,-step) if d<0 else np.arange(2800+step,t1,step);X=[]
        for t in T:
            sim.integrate(t);a,b,c=sim.particles[:3];X.append((t,c.x-a.x,c.y-a.y,c.z-a.z,a.z))
        O+=X
    O=np.array(sorted(O));t,x,y,z,za=O.T;A=(N.G*(N.M1+N.M2)*N.P0**2/(4*math.pi**2))**(1/3);R1=R1A*A;out=[]
    from scipy.interpolate import CubicSpline
    fx=CubicSpline(t,x);fy=CubicSpline(t,y);fz=CubicSpline(t,z);fa=CubicSpline(t,za)
    for i in np.where(np.sign(x[1:])!=np.sign(x[:-1]))[0]:
        g=np.linspace(t[i]-.6,t[i+1]+.6,2400);s=np.hypot(fx(g),fy(g));k=np.argmin(s);out.append((g[k]-(fa(g[k])+max(fz(g[k]),0))/C,s[k]/R1,fz(g[k])>0,math.hypot(fx(g[k],1),fy(g[k],1))/R1))
    return out,R1*215.03
def light():
    D={}
    for s in SECS:
        qlp.get(234331676,s);p=sorted(glob.glob(f'{qlp.CACHE}/{234331676:016d}_{s}_*.fits'))
        if p: d=fits.open(p[0])[1].data;f=d['SAP_FLUX'].astype(float);t=d['TIME'];ok=np.isfinite(t)&np.isfinite(f);D[s]=(t[ok],f[ok]/np.nanmedian(f),d['QUALITY'][ok])
    return D
if __name__=='__main__':
    x=json.load(open(os.path.join(HERE,'r3244-joint-leaveout.json')))['-1']['x'];rng=np.random.default_rng(3);ch=np.load(os.path.join(HERE,'r3244-posterior-chain.npz'))['chain'].reshape(-1,13);dr=ch[rng.choice(len(ch),60,replace=False)]
    with Pool(4) as p: R=p.map(passages,[x+[1.2]]+list(dr),chunksize=2)
    best,R1=R[0];D=light();print(f'primary radius {R1:.2f} Rsun in the best solution\npassages of the third star over the primary that fall in or near TESS light: predicted time (posterior 16-84%), sky separation in primary radii at the solution\'s own tilt, light')
    for t,s,fr,v in best:
        ot=[min(o,key=lambda e:abs(e[0]-t)+1e3*(e[2]!=fr)) for o,_ in R[1:]];lo,md,hi=np.percentile([e[0] for e in ot],[16,50,84]);sl,sh=np.percentile([e[1] for e in ot],[16,84])
        for sec,(tt,f,q) in D.items():
            if tt[0]-1<t<tt[-1]+1:
                k=np.abs(tt-t)<.12;o=(np.abs(tt-t)>.5)&(np.abs(tt-t)<1.2);dip=1e3*(np.median(f[o])-np.median(f[k])) if k.sum()>3 and o.sum()>3 else np.nan
                print(f'  s{sec:3d} BTJD {t:9.3f} ({md:.3f}, {lo:.3f} to {hi:.3f}) {"in front" if fr else "behind  "} separation {s:4.2f} ({sl:.2f}-{sh:.2f}) R1, {v:4.2f} R1/d; light {k.sum()} cadences ({(q[k]!=0).sum()} flagged), {dip:+.1f} ppt below its surroundings')
    print('later passages:');[print(f'  BTJD {t:9.3f} {"in front" if fr else "behind"} {s:.2f} R1') for t,s,fr,v in best if t>4360]
