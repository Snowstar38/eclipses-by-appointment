"""Third light from the eclipse shape alone for relation.py's clean rows over 20% from the yardstick radius and for 20 rows within 5% of the sample's median
(lg_e < 0.015): eclipse_fit.py with the light outside the eclipsed star stepped over L3 = 0-0.75; dchi2 in units of the best fit's reduced chi2 and red noise.
Run from the repository root:  python3 reviews/duet-findings/masses/companions/third_light.py > reviews/duet-findings/masses/companions/third-light-output.txt   (2 min)
With the argument k1: the rows of triples/k1_test.py under M2/R2 0.7 instead, L3 0-0.8 in tenths, to third-light-k1-output.txt."""
import os,sys,warnings,numpy as np,pandas as pd,eclipse_fit as fit
from multiprocessing import Pool
warnings.filterwarnings('ignore');S0=fit.S.copy();q=pd.read_csv(os.path.join(fit.H,'companions.csv')).set_index('row_id');q=q[q.good]
OUT=list(q[abs(q.dR)>.2].sort_values('dR').index);CT=list(q[(abs(q.dR-q.dR.median())<.05)&(q.lg_e<.015)].sample(20,random_state=1).index);LS=(0,.15,.3,.45,.6,.75)
if 'k1' in sys.argv:
    k=pd.read_csv(os.path.join(fit.H,'..','..','triples','k1-test.csv')).set_index('row_id');k=k[(k.R1<3)&k.R2.between(.12,.75)&~(k.d2/k.d1>.35)&(k.ratio<.7)].sort_values('ratio');OUT=[r for r in k.index if r in S0.index];CT=[];LS=(0,.1,.2,.3,.4,.5,.6,.7,.8);q=pd.DataFrame({'dR':k.ratio})
def job(a):
    r,l=a;fit.S=S0.copy();d=S0.d2[r];fit.S.loc[r,'d2']=(0 if d!=d else d)+l/(1-l);o=fit.job(r);return r,l,o.get('chi2',np.nan),o.get('dof',np.nan),o.get('beta',np.nan)
if __name__=='__main__':
    with Pool(4) as p: d=pd.DataFrame(p.map(job,[(r,l) for r in OUT+CT for l in LS],chunksize=1),columns=['r','l','c','n','b'])
    T={}
    for g,R in(('outlier',OUT),('control',CT)):
        for r in R:
            z=d[d.r==r];m=z.c.min();x=((z.c-m)/(max(1,m/z.n.iloc[0])*z.b.min()**2)).values;T[r]=(g,*x);print((f'{r}: M2/R2 {q.dR[r]:.2f}; ' if 'k1' in sys.argv else f'{g} {r}: dR {q.dR[r]:+.2f}; ')+', '.join(f'{l}: {a:.1f}' for l,a in zip(LS,x)))
    if 'k1' in sys.argv: sys.exit()
    t=pd.DataFrame(T,index=['g',*LS]).T
    for g,k in t.groupby('g'): print(f'{g}: {len(k)} rows; L3 0.45 worse by 9 or more: {(k[.45]>=9).sum()}; 0.6: {(k[.6]>=9).sum()}; best at 0.3 or more: {(k[list(LS)].astype(float).idxmin(axis=1)>=.3).sum()}')
