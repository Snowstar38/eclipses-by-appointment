"""Would the search have seen a field giant's oscillation in the quiet eclipsing giants?  Randomly driven, damped modes on a comb at the Gaia radius's nu_max, with A times the expected power, are added to each star's own light (rate.csv's stars) and searched for with osc.py.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/inject.py [A ...] > reviews/duet-findings/masses/oscillations/inject-output.txt   (default 1 and 0.4; 10 s each)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,osc
from multiprocessing import Pool
A=1.
def synth(t,nm,rng):
    d=.267*nm**.764;e=.601+.632*np.log10(d);sg=.66*nm**.88/2.355;y=np.zeros(len(t));area=2.03e7*nm**-2.38*.72*sg*np.sqrt(2*np.pi);M=[]   # ppm^2 in all modes
    for n in range(3,25):
        for off,v in((0,1),(-.125,.7),(.5,1.5)):
            f=d*(n+e+off);h=v*np.exp(-(f-nm)**2/2/sg**2)
            if h>.01: M.append((f,h))
    H=sum(h for f,h in M);x=(t-t[0])*.0864
    for f,h in M:     # each mode a damped, randomly driven wave: slowly wandering amplitudes with a 0.1-uHz width
        s=np.sqrt(area*h/H);k=np.arange(0,x[-1]+4,1.6);a=rng.normal(size=(2,len(k)+4))
        for j in range(1,a.shape[1]): a[:,j]=.6*a[:,j-1]+.8*a[:,j]
        kk=np.arange(a.shape[1])*1.6;y+=s*(np.interp(x,kk,a[0])*np.cos(2*np.pi*f*x)+np.interp(x,kk,a[1])*np.sin(2*np.pi*f*x))
    return y*1e-6
def go(a):
    t,L,r,A=a;rng=np.random.default_rng(t);nm=r['numax'];L=[(s,c,dt,tt,f+A**.5*np.sinc(nm*1e-6*dt)*synth(tt,nm,rng)) for s,c,dt,tt,f in L]
    x=osc.one((t,L,tuple(r[k] for k in('P','T0','dur','ps')),nm));return t,x[7],x[8],x[9]
if __name__=='__main__':
    D=osc.lights('giants');s=osc.stars('giants').join(pd.read_csv(os.path.join(osc.H,'rate.csv')).set_index('tic')[['Ra','p','seen']],how='inner')
    for A in [float(x) for x in sys.argv[1:]] or [1.,.4]:
        with Pool(4) as p: R=p.map(go,[(t,D[t],s.loc[t].to_dict(),A) for t in s.index if 9<s.numax[t]<255],chunksize=3)
        d=pd.DataFrame(R,columns='tic nm D amp'.split()).set_index('tic').join(s[['row_id','Ra','p','seen']]);d['found']=(d.D>12)&d.amp.between(.08,3);print('power %.1f of a field giant\'s, added to the giants that show none:'%A)
        for lo,hi in((0,.06),(.06,.08),(.08,.1),(.1,.128),(.128,.16),(.16,.25),(.25,.4),(.128,.4)): k=d[d.Ra.between(lo,hi,inclusive='left')&~d.seen];print(f'  R1/a {lo}-{hi}: {len(k)} giants, found again in {k.found.sum()} (field rate asks {k.p.sum():.1f})')
