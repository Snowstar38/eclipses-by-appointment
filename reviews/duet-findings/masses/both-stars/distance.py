"""Distances of the measured pairs from their eclipses and velocities alone, against Gaia's parallaxes.  Radii from results.csv, the colour's temperature (split between the stars by the eclipses' surface brightnesses),
a bolometric correction and G give the distance modulus; the parallax is compared, never used: the radii are those of fit.py with NOPHOT=1 (results-no-photometry.csv).
Run from the repository root:  python3 reviews/duet-findings/masses/both-stars/distance.py > reviews/duet-findings/masses/both-stars/distance-output.txt"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../old-stars',H+'../../long-orbits']
import numpy as np,pandas as pd,isofit as IF
r=pd.read_csv(H+'results-no-photometry.csv').set_index('row_id');s=pd.read_csv(H+'sample.csv').set_index('row_id').loc[r.index];rng=np.random.default_rng(0);O=[]          # R2276 is left out: Gaia's own parallax error there is 9% (RUWE 22)
SUN=5772/IF.Tcol(.82,0.)          # the colour relation puts a star of the Sun's colour (BP-RP 0.82) 1.5% too cool
for k,x in r.iterrows():
    q=s.loc[k]
    if not(q.G==q.G and q.plx==q.plx) or k=='R2276': continue
    A0=q.AG if q.AG==q.AG and q.AG<.9 else .7*(1-np.exp(-1000/q.plx/1500))*.35+.03;n=4000;A=np.clip(rng.normal(A0,max(.05,.4*A0),n),0,None)
    S=rng.normal(x.Rsum,x.Rsum_e,n);k_=rng.normal(x.Rs/x.Rp,np.hypot(x.Rs_e/x.Rs,x.Rp_e/x.Rp)*x.Rs/x.Rp/2**.5,n);Rp=S/(1+k_);Rs=S-Rp;t=x.Ts/x.Tp;l=(Rs/Rp)**2*t**4
    T=SUN*IF.Tcol(q.BP-q.RP-A/1.9,0.)*(1+rng.normal(0,.015,n));Tp=T*(1+l)/(1+l*t);Ts=Tp*t
    M=lambda R,T:4.74-2.5*np.log10(R*R*(T/5772.)**4)-IF.bc(np.clip(T,3900,8000));m=-2.5*np.log10(10**(-.4*M(Rp,Tp))+10**(-.4*M(Rs,Ts)));w=1000/10**((q.G-A-m+5)/5);O.append(dict(row_id=k,ratio=np.median(w)/(q.plx+.03),err=np.std(w)/(q.plx+.03),plx=q.plx,plx_eclipse=np.median(w),T=np.median(T),P=x.P,chi=x.chi))
o=pd.DataFrame(O).set_index('row_id');o.round(4).to_csv(H+'distance.csv',lineterminator='\n');print(o.round(3).to_string())
g=o[(o.err<.12)&(o.chi<4)]
def mean(v,e,n=300):          # robust: Student t, own scatter
    from scipy.stats import t as Td;from scipy.optimize import minimize
    f=lambda a:minimize(lambda p:-np.sum(Td.logpdf((a[0]-p[0])/np.hypot(a[1],np.exp(p[1])),4)-np.log(np.hypot(a[1],np.exp(p[1])))),[1,-3.5],method='Nelder-Mead').x;b=[f((v[i],e[i]))[0] for i in(rng.integers(0,len(v),len(v)) for _ in range(n))];p=f((v,e));return p[0],np.std(b),np.exp(p[1])
for nm,k in(('all',g.err>0),('parallax under 3.5 mas',g.plx<3.5),('over 3.5 mas',g.plx>=3.5),('inside 1.5 Rsun-like, T under 5900 K',g['T']<5900),('T over 5900 K',g['T']>=5900)):
    a=g[k];p=mean(a.ratio.values,a.err.values);print(f'{nm:40s} n {len(a):3d}  eclipse parallax / Gaia parallax {p[0]:.3f} +- {p[1]:.3f}, scatter beyond errors {p[2]:.3f}')
