"""How often the eclipsing giants ring, against field giants of the same magnitude, radius and number of sectors, by R1/a.  A logistic fit to the controls (magnitude, radius, sectors) gives each giant's chance of a detection; a star counts when D_near > 12 and amp_near is 0.08-3.  a takes 2.1 Msun for the pair.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/rate.py > reviews/duet-findings/masses/oscillations/rate-output.txt   (writes rate.csv)"""
import os,numpy as np,pandas as pd
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__));rng=np.random.default_rng(0)
def load(n):
    a=pd.read_csv(f'{H}/{n}-osc.csv').merge(pd.read_csv(f'{H}/{n}.csv').rename(columns={'numax':'numax_g'}),on='tic').drop_duplicates('tic');a=a[a.tess_mag.between(5,11.5)&a.R.between(4,18)&a.nsec.notna()].copy();a['seen']=(a.D_near>12)&a.amp_near.between(.08,3);return a
c,g=load('controls'),load('giants');S=lambda z:1/(1+np.exp(-z))
def X(a): t=a.tess_mag-9.5;r=np.log(a.R/8);n=np.log(a.nsec/4);return np.c_[np.ones(len(a)),t,r,n,t*r,t*t,r*r]
def fit(A,y): return minimize(lambda b:-(y*np.log(S(A@b)+1e-12)+(1-y)*np.log(1-S(A@b)+1e-12)).sum()+.02*(b[1:]**2).sum(),np.zeros(7)).x
A,y=X(c),c.seen.values.astype(float);b=fit(A,y);c['p']=S(A@b);g['p']=S(X(g)@b);B=[fit(A[i],y[i]) for i in(rng.integers(0,len(y),len(y)) for _ in range(40))]
print(len(c),'field giants, %.2f seen;'%y.mean(),len(g),'eclipsing giants, %.2f seen'%g.seen.mean());z=c.groupby(pd.cut(c.p,[0,.1,.3,.5,.7,.9,1]),observed=True).agg(n=('seen','size'),said=('p','mean'),seen=('seen','mean')).round(2);print('the fit on its own controls');print(z.to_string())
g['Ra']=g.R/g.a;g=g.sort_values('Ra')
def line(k,nm):
    p=k.p.values;e=p.sum();q=[S(X(k)@v).sum() for v in B];pr=(rng.random((200000,len(p)))<p).sum(1);n=int(k.seen.sum());print('  %-14s %3d giants: seen %2d, field rate asks %4.1f (+-%.1f by chance, +-%.1f in the rate); chance of so few %s'%(nm,len(k),n,e,np.sqrt((p*(1-p)).sum()),np.std(q),'%.2g'%(pr<=n).mean() if (pr<=n).any() else 'under 5e-06'))
print('by R1/a')
for lo,hi in((0,.06),(.06,.08),(.08,.1),(.1,.128),(.128,.16),(.16,.25),(.25,.4),(.4,3)): line(g[g.Ra.between(lo,hi,inclusive='left')],f'{lo}-{hi}')
line(g[g.Ra<.128],'under 0.128');line(g[g.Ra.between(.128,.4)],'0.128-0.4')
print('seen above 0.1:',', '.join('%s %.3f'%v for v in zip(g.row_id[g.seen&(g.Ra>.1)],g.Ra[g.seen&(g.Ra>.1)])))
k=g.seen&(g.Ra<.128);print('hump power over the expected, median: eclipsing %.2f (%d), field %.2f (%d)'%(g.amp_near[k].median(),k.sum(),c.amp_near[c.seen].median(),c.seen.sum()))
g[['row_id','tic','tess_mag','P','gaia_eccentricity','R','Ra','nsec','p','seen','D_near','amp_near','numax_near']].round(4).to_csv(f'{H}/rate.csv',index=False)
