"""R621 (TIC 369587471, 5.5412 d), R2573 (TIC 388239317, 10.7707 d) and R301 (TIC 308986181, 5.4023 d): primaries timed in every full-frame cube of TESS to sector 106 (cube clock; one eclipse shape a star, quadratic baselines), against Gaia DR4's outer orbits.
Three-body runs (clock_nbody.py) for the faint third star that DR4's photocentre asks for and for the near-twin, over masses between them and the outer node in steps of 45 deg, both omega branches, DR4's P, e, omega, T_p free within their errors; pair masses from census.csv's main-sequence total, split 0.72/0.28.
Then R301's curve against a parabola and circular orbits, as its DR4 orbit does not fit.  Each sector shares 0.2 min more.  Times of over 2.5 min error are left out.
Run from the repository root:  python3 reviews/duet-findings/triples/substellar/faint_cubes.py > reviews/duet-findings/triples/substellar/faint-cubes-output.txt   (offline, some minutes on four cores, from faint-cubes-times.csv; --times ROW TIC RA DEC P T0 T14_hours measures one star's times and prints them, network)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,inspect,numpy as np,pandas as pd
from scipy.optimize import least_squares
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import clock_nbody as N
F=os.path.join(H,'faint-cubes-times.csv')
def load(r):
    x=N.S.c.loc[r];d=pd.read_csv(F);d=d[(d.row_id==r)&(d.err_min<2.5)];t,e,c,s=(d[k].values for k in('btjd','err_min','cycle','sector'));P=x.P_pair;q=np.polyfit(c,t,1);W=np.linalg.cholesky(np.linalg.inv(np.diag(e**2)+.04*(s[:,None]==s[None]))).T
    C=np.array([x.period,x.eccentricity,x.arg_periastron,936.875+x.t_periastron]);E=np.array([x.period_error,x.eccentricity_error,x.arg_periastron_error,x.t_periastron_error]);return C,E,np.radians(x.inclination),q[0],q[1],c.astype(float),(t-q[1]-c*q[0])*1440,W,W@np.c_[np.ones(len(c)),c],s,x
def fit(a):
    r,m,b,o=a;z=load(r);M=(.72*z[10].M12,.28*z[10].M12)
    def f(u):
        if not 0<=z[0][1]+z[1][1]*u[1]<.85: return np.r_[np.full(len(z[5]),20.),u]
        y=z[7]@(z[6]-N.curve(z,z[0]+z[1]*u,M,m,b,np.radians(o)));return np.r_[y-z[8]@np.linalg.lstsq(z[8],y,rcond=None)[0],u]
    q=least_squares(f,np.zeros(4),diff_step=.05,x_scale=1.,max_nfev=7);return a,2*q.cost,q.x.round(1)
if __name__=='__main__':
    if '--times' in sys.argv:
        import r1296_times as X;r,tic,ra,de,P,T0,h=sys.argv[2:];X.TIC=int(tic);X.RA,X.DE,X.P,X.T0=map(float,(ra,de,P,T0));exec(inspect.getsource(X.times).replace('[.118,.1,.3]',f'[{float(h)/24},.2,.3]'),X.__dict__)
        from tess_stars2px import tess_stars2px_function_entry as g
        with Pool(4) as p: L=p.map(X.load,[(int(s),'cube') for s in g(X.TIC,X.RA,X.DE)[3] if 0<s<107],chunksize=1)
        for s,c,t,e in X.times([a for a in L if a],False): print(f'{r},{s},{c},{t:.5f},{e:.3f}')
        sys.exit()
    rows=[a for a in sys.argv[1:]] or ['R621','R2573']
    for r in rows:
        x=load(r)[10];lo,hi=x.m3_dark,x.m3_twin;MS=[lo,(lo*hi)**.5,.6*hi,hi]
        with Pool(4) as p: R=p.map(fit,[(r,m,b,o) for m in MS for b in(0,180) for o in range(0,360,45)],chunksize=1)
        z=load(r);print(f'{r}: {len(z[5])} primaries in {len(set(z[9]))} sectors, line chi2 {((z[7]@z[6]-z[8]@np.linalg.lstsq(z[8],z[7]@z[6],rcond=None)[0])**2).sum():.1f} for {len(z[5])-2}; pair {x.M12:.2f} Msun, DR4 {x.period:.0f} d')
        for m in MS: a,c,u=min((q for q in R if q[0][1]==m),key=lambda q:q[1]);print(f'   m3 {m:.2f} Msun: chi2 {c:.1f}; pulls {u}; node {a[3]}, omega +{a[2]}',flush=True)
    d=pd.read_csv(F);d=d[(d.row_id=='R301')&(d.err_min<2.5)]
    if len(sys.argv)<2:
        z=load('R301');c,y,W,s=z[5],z[6],z[7],z[9];t=d.btjd.values;g=lambda B:((W@y-W@B@np.linalg.lstsq(W@B,W@y,rcond=None)[0])**2).sum();k=(c-c.mean())/200;o=np.ones(len(c));Q=np.linalg.lstsq(W@np.c_[o,k,k*k],W@y,rcond=None)[0][2]/200**2*(365.25/z[3])**2
        G=np.geomspace(300,9000,400);v=[g(np.c_[o,k,np.sin(2*np.pi*t/p),np.cos(2*np.pi*t/p)]) for p in G];i=int(np.argmin(v));print(f'R301: {len(c)} primaries in {len(set(s))} sectors; line {g(np.c_[o,k]):.1f} for {len(c)-2}, parabola {g(np.c_[o,k,k*k]):.1f} for {len(c)-3} ({Q:+.2f} min/yr2), best circle {v[i]:.1f} for {len(c)-5} at {G[i]:.0f} d; circles within 4: {", ".join(str(round(p)) for p,a in zip(G,v) if a<v[i]+4)[:300]}')
