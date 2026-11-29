"""A28 (TIC 145034339): mass sum implied by each eclipse geometry that fits, from Gaia DR3 parallax and photometry.

Input: a28-geometry-grid.csv (a28_geometry.py), or another grid named on the command line. For each geometry with chi2 below the cut, the TESS light split
and radius ratio give the TESS surface-brightness ratio; Gaia's dereddened BP-RP then fixes both temperatures,
and M_G fixes the physical radii, hence a = R/r and M_tot = a^3/P^2. Blackbody synthetic photometry in top-hat
bands, colours tied to an empirical Teff -> BP-RP dwarf sequence, M_G(Sun) = 4.67, DR3 parallax + 0.02 mas.
"""
import numpy as np, csv, os
from scipy.optimize import brentq
here=os.path.dirname(os.path.abspath(__file__))
h,c,k=6.626e-34,2.998e8,1.381e-23
def band(T,lo,hi):
    l=np.linspace(lo,hi,300)*1e-9; return np.trapezoid(l**-5/np.expm1(h*c/(l*k*T)),l)
BP,RP,G,TESS=(330,680),(630,1050),(400,1000),(600,1000)
emp=np.array([[4450,1.38],[5040,1.08],[5270,0.98],[5772,0.82],[5930,0.75],[6550,0.58],[7220,0.42],[7800,0.27]])
Tg=np.linspace(4000,9000,250)
bbcol=np.array([-2.5*np.log10(band(T,*BP)/band(T,*RP)) for T in Tg]); empcol=np.interp(Tg,emp[:,0],emp[:,1])
def blend_col(Ts,ws):
    fb=sum(w*band(T,*BP) for T,w in zip(Ts,ws)); fr=sum(w*band(T,*RP) for T,w in zip(Ts,ws))
    return np.interp(-2.5*np.log10(fb/fr),bbcol[::-1],empcol[::-1])
gaia=os.path.join(here,'..','..','2026-11-26-fable51-main-search-gaia','main-search-gaia-rows.csv')
g=[r for r in csv.DictReader(open(gaia)) if r['source_id']=='5547641825546896128'][0]
ebv=0.0107   # TIC E(B-V), tic-records.csv
Gm,col,plx=float(g['phot_g_mean_mag']),float(g['bp_rp'])-1.34*ebv,float(g['parallax'])+0.02
P=float(g['period']); K1,K2=float(g['semi_amplitude_primary']),float(g['semi_amplitude_secondary'])
e=float(g['eccentricity'])
Mgaia=1.036149e-7*(1-e*e)**1.5*(K1+K2)**3*P   # M sin^3 i, Msun (K km/s, P d)
def mass(rb,rs,fbig,plx=plx,l3=0.0):
    MG=Gm-2.74*ebv+5*np.log10(plx/100)-2.5*np.log10(1-l3)   # l3: share of G light from a third star
    qJ=((1-fbig)/rs**2)/(fbig/rb**2)
    Ts_of=lambda Tb: brentq(lambda T: band(T,*TESS)/band(Tb,*TESS)-qJ,2000,60000)
    try: Tb=brentq(lambda Tb: blend_col([Tb,Ts_of(Tb)],[rb**2,rs**2])-col,3500,9000)
    except ValueError: return None
    Ts=Ts_of(Tb)
    fG=rb**2*band(Tb,*G)+rs**2*band(Ts,*G)
    a=10**((4.67-MG)/5)/np.sqrt(fG/band(5772,*G))          # Rsun, since radii are in units of a
    return Tb,Ts,a,(a/215.032)**3/(P/365.25)**2,a*rb,a*rs
if __name__=='__main__':
    import sys
    GRID=sys.argv[1] if len(sys.argv)>1 else 'a28-geometry-grid.csv'
    print(f"A28 DR3: G {Gm:.3f}, BP-RP0 {col:.3f}, parallax {plx:.3f} mas (+0.02 zero point), RUWE {float(g['ruwe']):.2f}")
    print(f"Gaia SB2: M sin^3 i = {Mgaia:.3f} Msun, a sin i = {0.019758*np.sqrt(1-e*e)*(K1+K2)*P:.1f} Rsun")
    rows=[r for r in csv.DictReader(open(os.path.join(here,GRID)))]
    chis=np.array([float(r['chi2']) for r in rows]); cut=chis.min()+9.0   # ~3 sigma-ish band, 1 dof-like
    keep=[r for r in rows if float(r['chi2'])<=cut]
    print(f"{len(rows)} geometries in grid file, best chi2 {chis.min():.2f}; {len(keep)} within +9")
    out=[]
    for r in keep:
        m=mass(float(r['r_big']),float(r['r_small']),float(r['f_big_tess']))
        if m is None: continue
        out.append((r['case'],float(r['r_big']),float(r['r_small']),float(r['b_over_rsum']),float(r['f_big_tess']),float(r['chi2']))+m)
    for case in sorted(set(o[0] for o in out)):
        o=np.array([x[1:] for x in out if x[0]==case])
        M=o[:,8]
        print(f"\n{case}: {len(o)} geometries; r_big {o[:,0].min():.3f}-{o[:,0].max():.3f}, r_small {o[:,1].min():.3f}-{o[:,1].max():.3f},"
              f" b/rsum {o[:,2].min():.2f}-{o[:,2].max():.2f}, f_big {o[:,3].min():.2f}-{o[:,3].max():.2f}")
        print(f"  T_big {o[:,5].min():.0f}-{o[:,5].max():.0f} K, T_small {o[:,6].min():.0f}-{o[:,6].max():.0f} K, "
              f"R_big {o[:,9].min():.1f}-{o[:,9].max():.1f}, R_small {o[:,10].min():.1f}-{o[:,10].max():.1f} Rsun")
        print(f"  a {o[:,7].min():.0f}-{o[:,7].max():.0f} Rsun; M_tot {M.min():.2f}-{M.max():.2f} Msun "
              f"(best-chi2 {M[o[:,4].argmin()]:.2f}); over Gaia's {M.min()/Mgaia:.2f}-{M.max()/Mgaia:.2f}")
    best=min(keep,key=lambda r:float(r['chi2']))
    lo=min(out,key=lambda x:x[9])
    for name,(rb,rs,fb) in (('best fit',(float(best['r_big']),float(best['r_small']),float(best['f_big_tess']))),('lowest-mass fit',lo[1:3]+(lo[4],))):
        l3=brentq(lambda l: mass(rb,rs,fb,l3=l)[3]-Mgaia,0,0.95)
        print(f"{name}: Gaia's mass sum needs a third star giving {l3:.2f} of the G light")
    m0=mass(float(best['r_big']),float(best['r_small']),float(best['f_big_tess']))[3]
    m1=mass(float(best['r_big']),float(best['r_small']),float(best['f_big_tess']),plx=plx+0.06)[3]
    print(f"best fit at parallax +0.06 mas (about 3 sigma of DR3 error plus zero-point slack): M_tot {m1:.2f} (from {m0:.2f})")
    with open(os.path.join(here,GRID.replace('geometry-grid','mass')),'w',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(['case','r_big','r_small','b_over_rsum','f_big_tess','chi2','T_big','T_small','a_Rsun','M_tot','R_big','R_small'])
        for x in out: w.writerow([x[0]]+[f"{v:.4g}" for v in x[1:]])
