"""Gaia DR4 appointments in ZTF for the giants of G 12.5-15 (Fable 5.1's export, run 107 ask 4).
Sample: every row of reviews/2026-12-10-fable51-run107-giants/giants_dr4.csv but the Pulsation solutions. Each host's
radius comes from its M_G (no extinction), a temperature (GSP-Phot, else from BP-RP) and Andrae et al. (2018)'s
bolometric correction; M1 = 1.4 Msun; the companion takes the minimum mass of the mass function, a main-sequence
radius (M^0.8 below 1 Msun, M^0.57 above) and a g-band absolute magnitude interpolated on the main sequence. The
chance of an eclipse at either conjunction is (R1 + R2) over the separation there. Targets: chance > 0.10, P < 400 d, R1 < 40 Rsun, and a predicted transit deeper than 5 ppt or
occultation deeper than 1% in g (5,510); the 2,000 with the highest chance are searched, after the 41
EclipsingSpectroSB1 rows, which are the positive controls (Gaia has their eclipses).
Search: ZTF DR23 g and r light curves within 1.5" (ztf/ztf_lc.py, catflags 0, at least 30 points), relative flux
less a running median over +-max(10 d, 3 durations), less the first two orbital harmonics fitted per band (with
points 3 sigma low clipped; ellipsoidal, reflection and beaming), weights from each light curve's scaled MAD. For
each conjunction (A: Gaia's star behind, the companion in front; B: Gaia's star in front, the companion occulted),
from DR4's T_p (BTJD = t_periastron + 936.875), e and omega, a box of 0.6, 1 and 1.6 times the predicted
duration is slid over +-4 sigma of the conjunction phase (sigma = 1.5 x the quadrature sum of K1_error / K1 / 2 pi
and the period error carried from T_p to BTJD 2000), and the best box's z (depth over its weighted error) is
compared with the same search at 120 phases that avoid both conjunctions (null max, median, 90th percentile).
The best box is also scored in g and r alone and in the two halves of the data, and on how many cycles it holds.
`shift` repeats the search with T_p moved by a quarter period, the control for false alarms.
Modes (run from the repository root; needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix):
  python3 reviews/duet-findings/faint-giants/giant_appointments.py sample   -> giant-targets.csv
  python3 reviews/duet-findings/faint-giants/giant_appointments.py fetch    (ZTF light curves into ~/.cache/eba-ztf)
  python3 reviews/duet-findings/faint-giants/giant_appointments.py search [shift] -> giant-ztf-search[-shifted].csv
With EBA_FETCHED_ONLY=1 the search skips targets whose light curves are not in the cache (err 'not fetched')."""
import sys, os, importlib.util, numpy as np, pandas as pd, concurrent.futures as cf
from types import SimpleNamespace
HERE = 'reviews/duet-findings/faint-giants/'
spec = importlib.util.spec_from_file_location('zl', 'reviews/duet-findings/ztf/ztf_lc.py')
zl = importlib.util.module_from_spec(spec); spec.loader.exec_module(zl)

def sizes():
    """every giant with its radius, least companion and the chance, depth and length of its eclipses"""
    d = pd.read_csv('reviews/2026-12-10-fable51-run107-giants/giants_dr4.csv')
    d=d[~d.solution_type.str.startswith('Pulsation')].copy()
    T=d.teff_gspphot.where(d.teff_gspphot.between(3300,7500))
    # fallback teff from bp_rp (Mucciarelli-ish giant relation)
    x=d.bp_rp.clip(0.8,3.0); Tc=5040/(0.5323+0.4775*x-0.0344*x**2)  # rough giant colour-T (no reddening)
    d['T']=T.fillna(Tc)
    # BC_G (Andrae 2018) for 3300-8000
    t=d['T']-5772
    bc=np.where(d['T']>=4000, 6.000e-02+6.731e-05*t-6.647e-08*t**2+2.859e-11*t**3-7.197e-15*t**4,
                1.749+1.977e-03*t+3.737e-07*t**2-8.966e-11*t**3-4.183e-14*t**4)
    L=10**(-0.4*(d.m_g+bc-4.74)); d['R1']=np.sqrt(L)/(d['T']/5772)**2
    M1=1.4
    G=2.959122e-4 # AU^3/Msun/day^2
    P=d.period; e=d.eccentricity.fillna(0).clip(0,0.95)
    f=(1.0361e-7*(1-e**2)**1.5*d.k1**3*P)  # mass function Msun
    # min M2 solve m^3/(M1+m)^2=f
    m=np.full(len(d),0.3)
    for _ in range(60): m=np.cbrt(f*(M1+m)**2)
    d['M2']=m
    d['R2']=np.where(m<1, m**0.8, m**0.57)
    a=np.cbrt(G*(M1+m)*P**2/4/np.pi**2)*215.032
    d['a']=a
    w=np.radians(d.arg_periastron.fillna(90))
    # separation at conjunction A (companion in front, f=90-w): r=a(1-e^2)/(1+e cos f)
    rA=a*(1-e**2)/(1+e*np.sin(w)); rB=a*(1-e**2)/(1-e*np.sin(w))
    d['pA']=(d.R1+d.R2)/rA; d['pB']=(d.R1+d.R2)/rB
    d['p']=np.maximum(d.pA,d.pB)
    d['fill']=d.R1/(a*(1-e))
    d['depA']=(d.R2/d.R1)**2
    # companion g-band light: MS M_g ~ approximate from mass
    Mg2=np.interp(m,[0.2,0.4,0.6,0.8,1.0,1.2,1.5,2.0,3.0],[13.5,11.0,9.0,6.8,5.0,4.0,2.9,1.6,0.3])
    Mg1=d.m_g+0.25*(d.bp_rp-1.0)  # crude G->g
    d['depB']=1/(1+10**(-0.4*(Mg1-Mg2)))
    P_=d.period
    d['n_win']=2200/P_
    d['durA_h']=P_*24/np.pi*np.arcsin(np.clip((d.R1+d.R2)/rA,0,1))
    return d
def make_sample():
    d = sizes()
    K = np.cbrt(4 * np.pi**2)      # giant-targets.csv was drawn with separations K = 3.40 times too wide: the cuts keep that sample, its p, durations and fill are to be taken times K
    c = d[(d.p > 0.03 * K) & (d.fill < 0.9 * K) & (d.period < 400) & (d.R1 < 40) & ((d.depA > 0.005) | (d.depB > 0.01))]
    ctrl = d[d.solution_type == 'EclipsingSpectroSB1']
    T = pd.concat([ctrl, c.sort_values('p', ascending=False).head(2000)]).drop_duplicates('source_id')
    print(len(d), 'rows;', len(c), 'pass the cuts;', len(T), 'targets (', len(ctrl), 'controls )')
    T.to_csv(HERE + 'giant-targets.csv', index=False)
SEC=86400.
def mean_anom(nu,e):
    E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2)); return (E-e*np.sin(E))%(2*np.pi)
def conj_phase(e,w,kind):
    nu=(np.pi/2 if kind=='A' else 1.5*np.pi)-np.radians(w); return mean_anom(nu,e)/(2*np.pi)
def lcs(r):
    rows=zl.lightcurves(r.ra,r.dec,2.0)
    out=[]
    for x in rows:
        if x['filter'] not in 'gr' or x['sep']>1.5 or len(x['t'])<30: continue
        t,m=x['t'],x['mag']
        f=10**(-0.4*(m-np.median(m)))-1
        o=np.argsort(t); t,f=t[o],f[o]
        # running median detrend +-W days
        W=max(10.,3*r.durA_h/24)
        lo=np.searchsorted(t,t-W); hi=np.searchsorted(t,t+W)
        trend=np.array([np.median(f[a:b]) for a,b in zip(lo,hi)])
        f=f-trend
        s=1.4826*np.median(np.abs(f-np.median(f)))
        if not np.isfinite(s) or s<=0: continue
        out.append((x['filter'],t,f,s))
    return out
def boxz(ph,f,wt,day,c,h):
    d=np.abs(((ph-c+0.5)%1)-0.5)<=h
    n=d.sum()
    if n<3 or len(np.unique(day[d]))<2: return np.nan,n,np.nan
    W=wt[d].sum(); dep=-(f[d]*wt[d]).sum()/W
    return dep*np.sqrt(W),n,dep
def fetched(r):
    import hashlib
    tag = hashlib.md5(f'{r.ra:.6f},{r.dec:.6f},{2.0}'.encode()).hexdigest()[:16]
    return os.path.exists(os.path.join(zl.CACHE, tag + '.npz'))
def run(r):
    if os.environ.get('EBA_FETCHED_ONLY') and not fetched(r): return dict(source_id=r.source_id, err='not fetched')
    try: L=lcs(r)
    except Exception as ex: return dict(source_id=r.source_id,err=str(ex)[:60])
    if not L: return dict(source_id=r.source_id,err='nolc')
    Tp=r.t_periastron+936.875; P=r.period; e=0 if np.isnan(r.eccentricity) else r.eccentricity
    w=90 if np.isnan(r.arg_periastron) else r.arg_periastron
    t=np.concatenate([x[1] for x in L]); f=np.concatenate([x[2] for x in L])
    wt=np.concatenate([np.full(len(x[1]),1/x[3]**2) for x in L])
    band=np.concatenate([np.full(len(x[1]),x[0]) for x in L])
    res=dict(source_id=r.source_id,n=len(t),n_g=(band=='g').sum(),n_r=(band=='r').sum(),sig_g=np.nan,sig_r=np.nan,ell_g=np.nan,ell_r=np.nan)
    ph=((t-Tp)/P)%1; day=np.floor(t)
    # remove orbital harmonics (ellipsoidal, reflection, beaming) per band, iteratively clipping low points
    for b in ('g','r'):
        mk=band==b
        if mk.sum()<20: continue
        X=np.column_stack([np.ones(mk.sum())]+[fn(2*np.pi*k*ph[mk]) for k in (1,2) for fn in (np.sin,np.cos)])
        use=np.ones(mk.sum(),bool)
        for _ in range(3):
            c,*_=np.linalg.lstsq(X[use]*np.sqrt(wt[mk][use])[:,None],f[mk][use]*np.sqrt(wt[mk][use]),rcond=None)
            rr=f[mk]-X@c; sc=1.4826*np.median(np.abs(rr[use]))
            use=rr>-3*sc
        f[mk]=f[mk]-X@c
        res['ell_'+b]=np.hypot(c[3],c[4])
    for x in L: res['sig_'+x[0]]=x[3] if np.isnan(res['sig_'+x[0]]) else min(res['sig_'+x[0]],x[3])
    # timing error in phase
    dt=2000-Tp
    def cp(ee,ww,k): return conj_phase(np.clip(ee,0,0.95),ww,k)
    ew=0 if np.isnan(r.eccentricity_error) else r.eccentricity_error; ww_=0 if np.isnan(r.arg_periastron_error) else r.arg_periastron_error
    for k in 'AB':
        c0=cp(e,w,k)
        de=(cp(e+ew,w,k)-cp(max(e-ew,0),w,k))/2; dw=(cp(e,w+ww_,k)-cp(e,w-ww_,k))/2
        de=((de+0.5)%1)-0.5; dw=((dw+0.5)%1)-0.5
        kr=r.k1_error/r.k1 if (np.isfinite(r.k1_error) and r.k1>0) else 0.1
        pe=r.period_error if np.isfinite(r.period_error) else 0
        sph=1.5*np.sqrt((kr/(2*np.pi))**2+(dt*pe/P**2)**2)
        dur=(r.durA_h if k=='A' else r.durA_h*(1+e*np.sin(np.radians(w)))/(1-e*np.sin(np.radians(w))) )/24/P
        hs=[max(x*dur/2,3/24/P/2) for x in (0.6,1.0,1.6)]
        if not np.isfinite(sph): sph=0.05
        if not np.isfinite(dur) or dur<=0: dur=0.01
        hs=[max(x*dur/2,3/24/P/2) for x in (0.6,1.0,1.6)]
        R=min(4*sph,0.15)
        step=max(min(hs)/2,0.0005)
        grid=np.arange(-R,R+step/2,step)
        def scan(c):
            best=(-np.inf,0,0,0,0)
            for h in hs:
                for g in grid:
                    z,n,dep=boxz(ph,f,wt,day,(c+g)%1,h)
                    if np.isfinite(z) and z>best[0]: best=(z,n,dep,g,h)
            return best
        bz=scan(c0)
        # null centres: avoid both conjunctions
        cA,cB=cp(e,w,'A'),cp(e,w,'B'); ex=R+2*max(hs)+0.01
        nulls=[]; cs=(c0+np.linspace(0,1,120,endpoint=False))%1
        for c in cs:
            if min(abs(((c-cA+0.5)%1)-0.5),abs(((c-cB+0.5)%1)-0.5))<ex: continue
            nulls.append(scan(c)[0])
        nulls=np.array(nulls)
        z0,n0,d0=boxz(ph,f,wt,day,c0,hs[1])
        dd0=np.abs(((ph-c0+0.5)%1)-0.5)<=hs[1]
        Win=wt[dd0].sum(); dm=r.depA if k=='A' else 0.8*r.depB
        res[f'{k}_zexp']=dm*np.sqrt(Win) if (dd0.sum()>=3 and len(np.unique(day[dd0]))>=2) else 0.0
        sub={}
        if np.isfinite(bz[0]):
            cc=(c0+bz[3])%1; tm=np.median(t)
            for nm,mk in (('g',band=='g'),('r',band=='r'),('h1',t<tm),('h2',t>=tm)):
                sub[nm]=boxz(ph[mk],f[mk],wt[mk],day[mk],cc,bz[4])[0] if mk.sum()>10 else np.nan
            dd=np.abs(((ph-cc+0.5)%1)-0.5)<=bz[4]
            res[f'{k}_ncyc']=len(np.unique(np.floor((t[dd]-Tp)/P)))
        for nm in ('g','r','h1','h2'): res[f'{k}_z{nm}']=sub.get(nm,np.nan)
        res.update({f'{k}_z':bz[0],f'{k}_n':bz[1],f'{k}_dep':bz[2],f'{k}_off':bz[3]*P,f'{k}_hw_d':bz[4]*P,
                    f'{k}_sph':sph,f'{k}_z0':z0,f'{k}_dep0':d0,f'{k}_nnull':len(nulls),f'{k}_nnull_ok':int(np.isfinite(nulls).sum()),
                    f'{k}_pemp':(1+np.sum(nulls>=bz[0]))/(1+len(nulls)) if len(nulls) else np.nan,
                    f'{k}_nullmed':np.nanmedian(nulls) if len(nulls) else np.nan,
                    f'{k}_null90':np.nanpercentile(nulls,90) if len(nulls) else np.nan,f'{k}_nullmax':np.nanmax(nulls) if len(nulls) else np.nan})
    return res

def run2(d): return run(SimpleNamespace(**d))

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'sample': make_sample(); sys.exit()
    T = pd.read_csv(HERE + 'giant-targets.csv')
    if mode == 'fetch':
        with cf.ThreadPoolExecutor(8) as ex: list(ex.map(lambda r: zl.lightcurves(r.ra, r.dec, 2.0), T.itertuples()))
        sys.exit()
    shift = len(sys.argv) > 2 and sys.argv[2] == 'shift'
    if shift: T['t_periastron'] = T.t_periastron + 0.25 * T.period
    with cf.ProcessPoolExecutor(3) as ex: R = list(ex.map(run2, T.to_dict('records'), chunksize=4))
    pd.DataFrame(R).to_csv(HERE + ('giant-ztf-search-shifted.csv' if shift else 'giant-ztf-search.csv'), index=False, float_format='%.6g')
