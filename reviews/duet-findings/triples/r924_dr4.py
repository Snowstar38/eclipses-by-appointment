"""R924 (TIC 401912634): does Gaia DR4's 1,525-d photocentre orbit carry its eclipse times?
Sector means of the cube times in timing/untimed-clocks-events.csv (primaries and secondaries, an offset for each, 0.5-min floor) against a line, a parabola, DR4's Orbital row (dr4-older-outer-orbits.csv) with its light-travel
swing scaled by k (k = 1: the third body is dark), the same with P, e, omega and T_periastron moved at DR4's errors (omega and T_periastron taken 0, 0.7 or 0.9 correlated: the row's own correlation is not in the repository),
and circular orbits of any period.  Run from the repository root:  python3 reviews/duet-findings/triples/r924_dr4.py > reviews/duet-findings/triples/r924-dr4-output.txt   (20 s)"""
import os,numpy as np,pandas as pd
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(os.path.join(H,'..','timing','untimed-clocks-events.csv'));g=[]
for (k,s),x in d[d.row_id=='R924'].groupby(['kind','sector']):
    v=1/(x.err_min**2+.09);g.append((k,s,x.btjd.mean(),(v*x.oc_min).sum()/v.sum(),np.hypot(max(v.sum()**-.5,x.oc_min.std(ddof=1)/np.sqrt(len(x)) if len(x)>1 else 0),.5)))
g=pd.DataFrame(g,columns='k s t y e'.split());t,W=g.t.values,1/g.e.values
q=pd.read_csv(os.path.join(H,'dr4-older-outer-orbits.csv'));q=q[(q.row_id=='R924')&(q.solution_type=='Orbital')].iloc[0];U=q.semi_major_axis/q.parallax*np.sin(np.radians(q.inclination))*499.005/60
def kep(P,e,w,tp):
    M=2*np.pi*(t-tp-936.875)/P;M=(M+np.pi)%(2*np.pi)-np.pi;x=M+e*np.sin(M)
    for _ in range(40): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    n=2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2));return (1-e*e)/(1+e*np.cos(n))*np.sin(n+np.radians(w))
def fit(*X):
    A=np.c_[g.k=='p',g.k=='s',(t-2900)/1000,*X].astype(float)*W[:,None];c=np.linalg.lstsq(A,g.y*W,rcond=None)[0];return ((g.y*W-A@c)**2).sum(),c,np.sqrt(np.diag(np.linalg.inv(A.T@A)))
print(f'{len(g)} sector means; line chi2 {fit()[0]:.1f} for {len(g)-3}, parabola {fit(((t-2900)/1000)**2)[0]:.1f} for {len(g)-4}; DR4 photocentre orbit = {U:.2f} min of light travel')
D=(q.period,q.eccentricity,q.arg_periastron,q.t_periastron);c,p,s=fit(U*kep(*D));print(f'DR4 as published: chi2 {c:.1f} for {len(g)-4}, k {p[-1]:.1f} +- {s[-1]:.1f}; share of outer phases that fit as well {np.mean([fit(U*kep(*D[:3],D[3]+x))[0]<=c for x in np.linspace(0,D[0],300)]):.2f}')
S=(q.period_error,q.eccentricity_error,q.arg_periastron_error,q.t_periastron_error);r=np.random.default_rng(0)
for rho in(0,.7,.9):
    def z(v,full=0):
        if not(0<=v[1]<.95 and 200<v[0]<9000): return 1e6
        c,p,_=fit(U*kep(*v));a=[(x-y)/s for x,y,s in zip(v,D,S)];b=a[0]**2+a[1]**2+(a[2]**2+a[3]**2-2*rho*a[2]*a[3])/(1-rho**2);return (c,b,p[-1]) if full else c+b
    m=min((minimize(z,[x+s*r.normal()*1.5 for x,s in zip(D,S)],method='Nelder-Mead',options=dict(maxiter=600,xatol=.01,fatol=.01)) for _ in range(8)),key=lambda u:u.fun);a=z(m.x,1);print(f'moved within its errors (omega-Tp correlation {rho}): times {a[0]:.1f} + DR4 {a[1]:.1f}, P {m.x[0]:.0f} d ({(m.x[0]-D[0])/S[0]:+.1f} sigma), e {m.x[1]:.2f}, k {a[2]:.1f}')
G=np.geomspace(300,9000,900);R=[fit(np.sin(2*np.pi*t/P),np.cos(2*np.pi*t/P)) for P in G];ch=np.array([x[0] for x in R]);A=np.array([np.hypot(*x[1][-2:]) for x in R]);f=(A*60/499.005)**3/(G/365.25)**2;ok=(ch<ch.min()+9)&(f<1);i=np.flatnonzero(ok);b=np.split(i,np.flatnonzero(np.diff(i)>1)+1)
print(f'circular orbits within 9 of the best ({ch.min():.1f} for {len(g)-5}) with f(m3) under 1 Msun:');[print(f'   {G[j[0]]:.0f}-{G[j[-1]]:.0f} d: semi-amplitude {A[j].min():.0f}-{A[j].max():.0f} min, f(m3) {f[j].min():.2f}-{f[j].max():.2f} Msun, chi2 {ch[j].min():.1f}') for j in b if len(j)]
