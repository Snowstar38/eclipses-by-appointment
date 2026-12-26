"""R4612's bright star on the Hurley tracks: its density from the eclipses, Gaia's G, BP-RP and parallax.  Prints 16, 50 and 84% values.   Run from the repository root:  python3 reviews/duet-findings/triples/r4612_star3.py   (needs old-stars/tracks.py's grid)"""
import os,sys,numpy as np;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','old-stars'));import tracks as TR,isofit as IF
I=TR.load();rng=np.random.default_rng(0)
# star 3 of R4612: density from the eclipses, Gaia light and colour. G 12.764, BP-RP .825, plx 1.540 (DR4, whose fit has the 116-d wobble in it; DR3 gave 1.674)
rho,srho=.513,.012;G0,C0,plx=12.764464,13.093445-12.26844,1.5396+.03
n=400000;M=rng.uniform(.8,1.59,n);age=rng.uniform(.1,13,n);fe=rng.normal(0,.2,n);eb=np.abs(rng.normal(.05,.04,n));q=np.c_[np.log10(.014*10**fe).clip(np.log10(.0001),np.log10(.022)),M,age]
R,L,T=[10**i(q) for i in I];ok=np.isfinite(R)&np.isfinite(T);l3=rng.normal(.93,.02,n)
MG=4.74-2.5*np.log10(L)-IF.bc(T);mG=MG+5*np.log10(100/plx)+2.5*np.log10(l3)*1.0+2.7*eb
# colour of the blend: star 3 alone is bluer than the whole by about 0.03
Tc=IF.Tcol(C0-1.33*eb-.03,fe)
c2=((M/R**3-rho)/srho)**2+((mG-G0)/.05)**2+((T-Tc)/90)**2;w=np.where(ok,np.exp(-.5*c2),0);print('best',np.nanmin(np.where(ok,c2,np.nan)),'eff',w.sum()**2/(w**2).sum())
def q3(v): i=np.argsort(v);c=np.cumsum(w[i]);return np.round(np.interp([.16,.5,.84],c/c[-1],v[i]),3)
for n_,v in(('M3',M),('R3',R),('T3',T),('age',age),('fe',fe),('E(B-V)',eb)): print(n_,q3(np.nan_to_num(v)))
