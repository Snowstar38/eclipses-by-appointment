"""A73's age: its three stars, weighed by eclipses and Gaia's velocities, set on evolutionary tracks of one age and metallicity (old-stars/tracks.py), with Gaia's brightness, colour and parallax; and its path through the Galaxy.
Free: star 1's mass, age, [M/H], extinction. Held to: the mass 0.857 +- 0.04 (velocities, line width), star 1's density, the mass ratios, the light shares in TESS's band, M_G and BP - RP of the three together.
Run from the repository root:  python3 reviews/duet-findings/triples/a73_age.py   (needs cosmic-popsynth for the tracks, galpy, Astropy)"""
import os,sys,json,warnings,numpy as np;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','old-stars'));import tracks,isofit as F
x,_=json.load(open(os.path.join(H,'a73-photodyn-rv.json')));M1=x[12];rho=M1/x[14]**3;q2,q3=x[13]/M1,x[11]/M1;I=tracks.load();G,C,PLX,EB=11.2816,.8987,3.55,.104
def tot(m): return -2.5*np.log10(sum(10**(-.4*a) for a in m))
rng=np.random.default_rng(1);N=400000;m=rng.uniform(.74,1.12,N);a=rng.uniform(1,13.7,N);mh=rng.uniform(-1.7,.18,N);E=np.abs(rng.normal(EB,.05,N))
def star(mm,aa,zz):
    """Radius, temperature, M_G, BP - RP (Mucciarelli et al. 2021) and a TESS-band magnitude (G - 0.45 at the Sun's colour, 0.35 per mag of colour)."""
    P=np.c_[np.log10(.014)+zz,mm,aa];R,L,T=[10**i(P) for i in I];g=4.74-2.5*np.log10(L)-F.bc(np.clip(T,3400,8000));th=5040/T;qa=-.0353;qb=.5092-.0395*zz;qc=.4929+.0192*zz-.0020*zz*zz-th;c=(-qb+np.sqrt(np.maximum(qb*qb-4*qa*qc,0)))/2/qa;c=np.clip(c,.3,2.8);return R,T,g,c,g-.45-.35*(c-.82)
A=[star(m*f,a,mh) for f in(1,q2,q3)];R1=A[0][0];gg=tot([s[2] for s in A]);bp=[s[2]+.33*(s[3]-.82) for s in A];rp=[b-s[3] for b,s in zip(bp,A)];col=tot(bp)-tot(rp);tt=tot([s[4] for s in A]);sh=[10**(-.4*(s[4]-tt)) for s in A]
MG=G+5*np.log10(PLX/100)-2.6*E;c0=C-1.33*E
chi=((m-.857)/.04)**2+((m/R1**3/rho-1)/.04)**2+((gg-MG)/.08)**2+((col-c0)/.03)**2+((sh[1]-x[17])/.03)**2+((sh[2]-x[18])/.02)**2;chi=np.where(np.isfinite(chi),chi,1e9);w=np.exp(-.5*(chi-chi.min()))
def pct(v): j=np.argsort(v);c=np.cumsum(w[j]);return np.interp([.16,.5,.84],c/c[-1],v[j])
print('chi2 %.1f for 6 terms, %d effective draws'%(chi.min(),w.sum()**2/(w*w).sum()))
for n,v in(('star 1 (Msun)',m),('age (Gyr)',a),('[M/H]',mh),('E(B-V)',E),('T1 (K)',A[0][1]),('R1 (Rsun)',R1),('star 2 light',sh[1]),('star 3 light',sh[2])): print('  %-14s %.3f (%.3f to %.3f)'%(n,*pct(v)[[1,0,2]]))
j=chi.argmin();print('  best draw: M1 %.3f age %.1f [M/H] %.2f; share of draws older than 8 Gyr %.3f, 10 Gyr %.3f'%(m[j],a[j],mh[j],w[a>8].sum()/w.sum(),w[a>10].sum()/w.sum()));print('  share with [M/H] above -0.4: %.3f; least chi2 there %.1f, above -0.2 %.1f'%(w[mh>-.4].sum()/w.sum(),chi[mh>-.4].min(),chi[mh>-.2].min()))
import astropy.units as u
from astropy.coordinates import SkyCoord
v=SkyCoord(ra=310.554*u.deg,dec=78.340*u.deg,distance=1000/PLX*u.pc,pm_ra_cosdec=5.9*u.mas/u.yr,pm_dec=37.08*u.mas/u.yr,radial_velocity=-12.5*u.km/u.s).galactic.velocity.d_xyz.to(u.km/u.s).value+np.array([11.1,12.24,7.25]);f=lambda s,w:w*np.exp(-v[0]**2/2/s[0]**2-(v[1]-s[3])**2/2/s[1]**2-v[2]**2/2/s[2]**2)/(s[0]*s[1]*s[2]);print('U V W %.0f %.0f %.0f km/s; thick over thin disc %.2f'%(*v,f((67,38,35,-46),.06)/f((35,20,16,-15),.94)))
