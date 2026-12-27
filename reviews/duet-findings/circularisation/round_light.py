"""Eccentricities of giants' orbits by the mass function of the unseen companion: Gaia DR4's velocity orbits of 76,911 giants (reviews/2026-12-10-fable51-run107-giants; K1 over 6 errors, significance over 8, error of e under 0.05, giant smaller than 0.12 of the orbit so that no tide has rounded it).
Edge: the largest mass function of a bare core (Tauris & Savonije 1999) beside 1.4 Msun at that period; light = 0.05-1 of it, heavy = 1.4-10.  Each light giant is set against its 10 nearest heavy ones in period, brightness, colour and M_G.  Errors: resampling stars.
Run from the repository root:  python3 reviews/duet-findings/circularisation/round_light.py > reviews/duet-findings/circularisation/round-light-output.txt   (20 s)"""
import os,numpy as np,pandas as pd;from scipy.spatial import cKDTree;from scipy.stats import fisher_exact
H=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(H+'/../../2026-12-10-fable51-run107-giants/giants_dr4.csv');d=d[(d.k1/d.k1_error>6)&(d.significance>8)].copy();rng=np.random.default_rng(5)
d['f']=1.0361e-7*d.k1**3*d.period*(1-d.eccentricity**2)**1.5;c=(d.period/1.2e5)**(1/4.5)+.12;d['x']=d.f/(c**3/(c+1.4)**2)
L=.4*(4.74-(d.m_g-.25-np.interp(d.bp_rp,[.9,1.2,1.5,2,2.5,3.5],[0,.2,.4,.9,1.6,2.8])));T=np.interp(d.bp_rp,[.85,1.,1.2,1.5,2.,3.],[5500,5050,4650,4200,3800,3400]);d['ra']=10**(L/2)*(5772/T)**2/((2*(d.period/365.25)**2)**(1/3)*215);q=d[(d.ra<.12)&(d.eccentricity_error<.05)]
print(len(d),'orbits,',len(q),'with a sharp eccentricity and a small giant');X=[.05,.2,.5,1,1.4,3,10]
print('\nshare with e under 0.1, by mass function over the edge')
for lo,hi in((60,150),(150,300),(300,500),(500,800),(800,1200),(1200,2000)): k=q[q.period.between(lo,hi)];print(f'  {lo:4d}-{hi:<4d} d  '+'  '.join(f'{a:g}-{b:g}: {100*(v.eccentricity<.1).mean():.0f}% of {len(v)}' for a,b in zip(X[:-1],X[1:]) for v in [k[k.x.between(a,b)]]))
F=lambda v:np.c_[np.log(v.period)/.1,(v.g-13)/.5,(v.bp_rp-1.2)/.15,v.m_g/.8]
print('\nlight against matched heavy: eccentricities in steps of 0.1, and the least share of light ones that must come from a rounder kind (from the share with e over 0.3)')
for lo,hi in((150,300),(300,500),(500,800),(800,1200),(1200,2000)):
    k=q[q.period.between(lo,hi)];u,v=k[k.x.between(.05,1)],k[k.x.between(1.4,10)];_,j=cKDTree(F(v)).query(F(u),k=10);eu=u.eccentricity.values;ev=v.eccentricity.values[j];h=lambda x:np.round(np.histogram(x,np.arange(0,.95,.1))[0]/np.size(x),2)
    g=lambda i:1-(eu[i]>.3).mean()/(ev[i]>.3).mean();B=[g(rng.integers(0,len(u),len(u))) for _ in range(1000)];n=(eu<.1).sum();m=(v.eccentricity<.1).sum()
    print(f'  {lo}-{hi} d: {len(u)} light {h(eu)}\n             matched heavy {h(ev)}\n             e under 0.1: light {n/len(u):.3f}, matched heavy {(ev<.1).mean():.3f} (unmatched {m} of {len(v)}, p {fisher_exact([[n,len(u)-n],[m,len(v)-m]])[1]:.1g}); e under 0.3: {(eu<.3).mean():.3f}, {(ev<.3).mean():.3f}; rounder kind at least {g(np.arange(len(u))):.2f} +- {np.std(B):.2f}; median period {u.period.median():.0f}, {np.median(v.period.values[j]):.0f} d; error of e {u.eccentricity_error.median():.3f}, {np.median(v.eccentricity_error.values[j]):.3f}')
