"""Which old giants have been stripped?  A red giant of the thick disc or halo weighs about 0.8-1 Msun, since heavier stars of that age are gone; the tide in its light and Gaia's velocity orbit weigh it, and a stripped one stands out.
Sample: stars of old-stars/kinematics.csv that move like the thick disc or halo (tdd > 20 or htd > 0.05), M_G < 3, orbits of 5-70 d with K1 > 12 km/s, photometric radius over 0.13 of the axis (for a 0.8-Msun giant).
Steps: `light` (network, 1 min): QLP light in 2-h bins, harmonics 1-3 of the orbit, sector offsets and slopes (old-giants.csv).  Default: masses.  Clean tides only: the half-period harmonic larger than the first (spots), twice the third, over 3 ppt, in three or more sectors; `*` marks the ones where it is twice the first as well.
For each, draws of mass ratio, inclination (isotropic), limb and gravity darkening (tables of roche_tide.py), dust (flat, E(B-V) 0-0.1, or 0-0.3 within 15 deg of the plane) held to the second harmonic (6%) and the radius that Gaia's brightness, colour and parallax give (7%).  Spots add to the first harmonic, so that one is not used.
Run from the repository root:  python3 reviews/duet-findings/masses/giants/old_giants.py [light]   (Astropy for the light, SciPy)"""
import os;os.environ['OMP_NUM_THREADS']=os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from scipy.optimize import brentq
from scipy.interpolate import RegularGridInterpolator as RG
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');V=os.path.join(D,'..');sys.path[:0]=[H,os.path.join(D,'long-orbits')];import roche_tide as R
OUT=os.path.join(H,'old-giants.csv')
def phot(MG,C,E):
    """Radius, luminosity, temperature from M_G and BP-RP (giants, Mucciarelli et al. 2021; Andrae et al. 2018 bolometric corrections, cool branch) for a reddening E(B-V)."""
    c=C-1.33*E;T=5040/(.5323+.4775*c-.0344*c*c);d=T-5772;b=np.where(T>4000,.06+6.731e-5*d-6.647e-8*d**2+2.859e-11*d**3-7.197e-15*d**4,1.749+1.977e-3*d+3.737e-7*d**2-8.966e-11*d**3-4.183e-14*d**4);L=10**(.4*(4.74-(MG-2.6*E+b)));return np.sqrt(L)*(5772/T)**2,L,T
def sample():
    k=pd.read_csv(os.path.join(D,'old-stars','kinematics.csv'));q=k[((k.htd>.05)|(k.tdd>20))&(k.M_G<3)&k.P_orbit.between(5,70)&(k.K1>12)].copy()
    m=pd.read_csv(os.path.join(V,'2026-11-26-fable51-main-search-gaia','main-search-gaia-rows.csv')).drop_duplicates('source_id').set_index('source_id');s=pd.read_csv(os.path.join(V,'..','catalogue','systems-table.csv'),low_memory=False).drop_duplicates('gaia_dr3_source_id').set_index('gaia_dr3_source_id');q['tic']=q.source_id.map(m.tic).fillna(q.source_id.map(s.tic));ra,dec=pd.concat([m.ra,s.ra_deg]),pd.concat([m.dec,s.dec_deg]);ra,dec=ra[~ra.index.duplicated()],dec[~dec.index.duplicated()];q=q[q.tic.notna()];q['tic']=q.tic.astype(int)
    q['R']=phot(q.M_G,q.bp_rp,0.)[0];q['f']=1.0361e-7*q.K1**3*q.P_orbit*(1-q.e**2)**1.5;m2=np.array([brentq(lambda m:(m*.94)**3/(.8+m)**2-f,.01,20) for f in q.f]);q['ra']=q.R/((m2+.8)**(1/3)*(q.P_orbit/365.25)**(2/3)*215.03);q=q[(q.ra>.13)&(q.ra<.45)]
    import astropy.units as u;from astropy.coordinates import SkyCoord
    q['b']=SkyCoord(q.source_id.map(ra).values*u.deg,q.source_id.map(dec).values*u.deg).galactic.b.deg;return q.drop_duplicates('tic').sort_values('ra',ascending=False)
def one(r):
    import qlp
    L=qlp.allsec(r.tic);T,F,S=[],[],[]
    for s,(t,f) in sorted(L.items()):
        u,i=np.unique(np.floor(t*12).astype(int),return_inverse=True);n=np.bincount(i);t=np.bincount(i,t)/n;f=np.bincount(i,f/np.median(f))/n;g=np.diff(t)>.4;ed=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];k=np.min(np.abs(t[:,None]-ed[None]),1)>.25;T+=list(t[k]);F+=list(f[k]);S+=[s]*k.sum()
    if not T: return None
    T,F,S=map(np.array,(T,F,S));b=None
    for P in r.P_orbit*(1+(np.linspace(-.006,.006,25) if np.ptp(T)>300 else np.zeros(1))):
        ph=2*np.pi*T/P;C=[g(k*ph) for k in(1,2,3) for g in(np.cos,np.sin)]
        for a in np.unique(S): m=S==a;x=np.where(m,(T-T[m].mean())/13,0.);C+=[np.where(m,x**j,0.) for j in(0,1)]
        M=np.array(C).T;w=np.ones(len(T))
        for _ in range(6): W=M*w[:,None];c=np.linalg.solve(W.T@W+1e-6*np.eye(M.shape[1]),W.T@(F*w));e=F-M@c;sd=1.4826*np.median(np.abs(e));w=np.sqrt(1/(1+(e/3/sd)**2))
        if b is None or sd<b[0]: b=(sd,P,[1e3*np.hypot(c[2*k],c[2*k+1]) for k in range(3)])
    return dict(tic=r.tic,sectors=len(L),P_light=b[1],scatter=1e3*b[0],a1=b[2][0],a2=b[2][1],a3=b[2][2])
Q=np.array([.4,.6,.9,1.3,1.9,2.8,4.2,6.5]);X=np.array([.3,.4,.5,.6,.7,.78,.86,.93,.98]);I=np.array([90.,75,65,55,45,35]);U=(.25,.55);Y=(.15,.5)
def table():
    J=[(q,x*R.lobe(q),i,u,.2,y) for q in Q for x in X for i in I for u in U for y in Y]
    with Pool(4) as z: Z=np.array(z.starmap(R.amp,J,chunksize=24)).reshape(len(Q),len(X),len(I),2,2,3)
    return RG((np.log(Q),X,np.cos(np.radians(I)),U,Y),-Z[...,1])
def weigh(r,g,n=400000):
    z=np.random.default_rng(3);S=np.c_[z.uniform(np.log(.4),np.log(6.5),n),z.uniform(.3,.98,n),z.uniform(0,np.cos(np.radians(35)),n),z.uniform(*U,n),z.uniform(*Y,n)];q=np.exp(S[:,0]);si=np.sqrt(1-S[:,2]**2);M1=r.f*(1+q)**2/(q*si)**3;p=q**(-1/3);lobe=.49*p*p/(.6*p*p+np.log(1+p));R1=S[:,1]*lobe*(M1*(1+q)*(r.P_orbit/365.25)**2)**(1/3)*215.03
    E=z.uniform(0,.1 if abs(r.b)>15 else .3,n);Rp=phot(r.M_G,r.bp_rp,E)[0];w=np.exp(-.5*(((1e3*g(S)-r.a2)/(.06*r.a2+.5))**2+((R1/Rp-1)/.07)**2));f=lambda v:(lambda j:np.interp([.5,.16,.84,.975],np.cumsum(w[j])/w.sum(),v[j]))(np.argsort(v));return f(M1),f(q*M1),f(S[:,1]),w.sum()**2/(w*w).sum()
if __name__=='__main__':
    if 'light' in sys.argv:
        q=sample();
        with ThreadPoolExecutor(6) as p: L=pd.DataFrame([x for x in p.map(one,q.itertuples()) if x])
        q.merge(L,on='tic')['source_id tic row_id P_orbit P_light e K1 M_G bp_rp b U V W tdd htd R f ra sectors scatter a1 a2 a3'.split()].round(5).to_csv(OUT,index=False,lineterminator='\n')
    d=pd.read_csv(OUT);c=d[(d.a2>d.a1)&(d.a2>2*d.a3)&(d.a2>3)&(d.sectors>=3)];g=table();print(len(d),'old giants with light;',len(c),'with a clean tide.  TIC, row, P, K1, R (no dust), tide (ppt), sectors: giant, companion (Msun), share of the Roche lobe')
    O=[]
    for r in c.itertuples(): a,b,x,n=weigh(r,g);O.append(a[0]);print('  %s%d %s %.2f d %.1f km/s %.1f Rsun %.1f ppt %d: %.2f (%.2f-%.2f, under %.2f at 97.5%%) %.2f (%.2f-%.2f) %.2f  [%d draws]'%('*' if r.a2>2*r.a1 else ' ',r.tic,r.row_id if isinstance(r.row_id,str) else '-',r.P_orbit,r.K1,r.R,r.a2,r.sectors,*a,*b[:3],x[0],n))
    print('median giant %.2f Msun'%np.median(O))
