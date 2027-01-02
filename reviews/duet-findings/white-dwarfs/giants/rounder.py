"""At one period, the rounder the orbit the heavier the white dwarf: the heavier kind beside Sun-like stars, weighed by DR4's sky orbits, by e.   python3 rounder.py > rounder-output.txt   (10 s)
One bell curve over the smooth spread of partners that orbits of e > 0.5 show at the same periods, between 0.48 and 0.90 Msun."""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/../';r=pd.read_csv(H+'round-orbits.csv.gz');b=pd.read_csv(H+'barium-orbits.csv.gz');b=b[(b.snr>12)&b.m1.between(.8,1.3)];S=pd.read_csv(H+'stretched-orbits.csv.gz');bb=np.arange(.48,.901,.02);c=(bb[1:]+bb[:-1])/2;rng=np.random.default_rng(1)
def em(h,T,it=300):
    m,s,w=.6,.06,.6
    for _ in range(it): G=np.exp(-.5*((c-m)/s)**2);G/=G.sum();q=w*G/(w*G+(1-w)*T);n=(h*q).sum();w=n/h.sum();m=(h*q*c).sum()/n;s=min(max(np.sqrt((h*q*(c-m)**2).sum()/n),.02),.1)
    return m,s,w
def peak(x,T): h=np.histogram(x,bb)[0].astype(float);z=em(h,T);e=np.std([em(rng.multinomial(int(h.sum()),h/h.sum()).astype(float),T,150)[0] for _ in range(60)]);return f'{z[0]:.3f} +- {e:.3f} (share {z[2]:.2f} of {int(h.sum())})'
for P0,P1 in((500,700),(700,900),(900,1100),(1100,1350),(1350,1700),(1700,2300)):
    T=np.histogram(S[S.period.between(P0,P1)&(S.eccentricity>.5)].m2_dark,bb)[0]+.5;T=np.convolve(np.r_[T[0],T,T[-1]],[.25,.5,.25],'valid');T/=T.sum();print(f'{P0}-{P1} d')
    for n,d,E in(('round orbits',r,((0,.03),(.03,.06),(.06,.1))),('stars with DESI spectra',b,((0,.07),(.07,.14),(.14,.25),(.25,.4)))): print('  ',n,'; '.join(f'e {u}-{v}: '+peak(d[d.period.between(P0,P1)&d.eccentricity.between(u,v)].m2_dark,T) for u,v in E))
