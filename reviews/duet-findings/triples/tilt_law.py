"""One law for the lean of a triple against its outer period P3, for last_eclipses.py: a share f of the triples leans by a half-normal of width s, the rest at random, with f = 1/(1+exp(-(a + b log10(P3/500 d)))) (or s growing as a power of P3 instead).
Fitted by maximum likelihood to the sample of tilts.py; ranges from 200 resamplings.   Run from the repository root:  python3 reviews/duet-findings/triples/tilt_law.py > reviews/duet-findings/triples/tilt-law-output.txt"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import numpy as np;from scipy.optimize import minimize
import tilts as T
T.B=[(l,h) for l,h in zip([0,2,4,6,9,12,16,21,27,34,42,52,64,77],[2,4,6,9,12,16,21,27,34,42,52,64,77,90])];T.NB=len(T.B);T.rng=np.random.default_rng(1)
a=T.sample();Q=T.like(a,20000);x=np.log10(a.P3.values/500);ed=np.array([b[0] for b in T.B]+[90.]);iso=-np.diff(np.cos(np.radians(ed)))
from scipy.special import erf
def core(s): s=np.atleast_1d(s)[:,None];c=erf(ed/s/2**.5);d=np.diff(c,axis=1);return d/d.sum(1,keepdims=True)
lg=lambda z:1/(1+np.exp(-np.clip(z,-30,30)))
def W(p,x,k): 
    if k=='share': f=lg(p[0]+p[1]*x);s=np.full(len(x),np.exp(p[2]))
    if k=='width': f=np.full(len(x),lg(p[0]));s=np.exp(np.clip(p[2]+p[1]*x*2.3026,-1,5))
    if k=='same': f=np.full(len(x),lg(p[0]));s=np.full(len(x),np.exp(p[1]))
    return f[:,None]*core(s)+(1-f)[:,None]*iso
def fit(k,i=slice(None),p0=None):
    g=lambda p:-np.log((Q[i]*W(p,x[i],k)).sum(1)+1e-12).sum();S=[p0] if p0 is not None else ([[1,0,2],[1,-1,1.5],[.5,-2,2.5],[2,1,2]] if k!='same' else [[1,2],[.5,1.5]]);return min((minimize(g,q,method='Nelder-Mead',options=dict(maxiter=3000)) for q in S),key=lambda r:r.fun)
if __name__=='__main__':
    b=fit('same');print(f'{len(a)} outer orbits; one law for all: share {lg(b.x[0]):.2f}, width {np.exp(b.x[1]):.1f} deg, -ln L {b.fun:.1f}')
    for k in('share','width'):
        r=fit(k);B=[];rg=np.random.default_rng(2)
        for _ in range(100): i=rg.integers(0,len(a),len(a));B.append(fit(k,i,r.x).x)
        B=np.array(B);print(f'{k} changes with period: a {r.x[0]:.2f}, b {r.x[1]:.2f} ({np.percentile(B[:,1],16):.2f} to {np.percentile(B[:,1],84):.2f}), width at 500 d {np.exp(r.x[2]):.1f} deg ({np.exp(np.percentile(B[:,2],16)):.1f}-{np.exp(np.percentile(B[:,2],84)):.1f}); -ln L {r.fun:.1f}, better by {b.fun-r.fun:.1f}')
        for P in(100,300,1000,3000): w=W(r.x,np.array([np.log10(P/500)]),k)[0];z=np.array([W(q,np.array([np.log10(P/500)]),k)[0][ed[1:]<=21].sum() for q in B]);print(f'   {P} d: within 21 deg {w[ed[1:]<=21].sum():.2f} ({np.percentile(z,16):.2f}-{np.percentile(z,84):.2f})')
