"""Both kinds of eclipse fitted together: beaming's lean changes sign between primaries and second eclipses, a lean shared by both does not.  lean = b x predicted + s x slope + c, over turning-light-stars.csv; errors by resampling stars (the joint fit was first made by errata).
Run from the repository root:  python3 reviews/duet-findings/spots/common_lean.py > reviews/duet-findings/spots/common-lean-output.txt   (20 s)"""
import os,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';t=pd.read_csv(H+'turning-light-stars.csv');t=t[(t.err<.02)&(t.lean.abs()<.04)].copy();t['wp']=t.W/t.P;rng=np.random.default_rng(3)
def own(q):
    r=np.abs(q.lean-q.pred).values;e=q.err.values;f=lambda s:np.percentile(r/np.hypot(e,s),68.3)-1;lo,hi=0.,.02
    if f(0)<0: return 0.
    for _ in range(40): m=(lo+hi)/2;lo,hi=(m,hi) if f(m)>0 else (lo,m)
    return lo
def est(A,y,w):
    r=np.ones(len(y))
    for _ in range(6): b=np.linalg.lstsq(A*(w*r)[:,None],y*w*r,rcond=None)[0];z=(y-A@b)*w;r=1/np.sqrt(np.sqrt(1+(z/2.5)**2))
    return b
def show(q,n):
    s=own(q);A=np.c_[q.pred,q.slope,np.full(len(q),1e-4)];y=q.lean.values;w=1/np.hypot(q.err.values,s);b=est(A,y,w);ix=list(q.reset_index(drop=True).groupby('row_id').indices.values());B=np.array([est(A[k],y[k],w[k]) for k in (np.concatenate([ix[i] for i in rng.integers(0,len(ix),len(ix))]) for _ in range(300))]).std(0)
    print(f'{n}: {len(q)} eclipses; beaming {b[0]:+.2f} +- {B[0]:.2f} of the prediction, spots {b[1]:+.2f} +- {B[1]:.2f}, shared lean {b[2]:+.1f} +- {B[2]:.1f} x 1e-4')
show(t,'all');g=t.groupby('row_id').kind.nunique();show(t[t.row_id.map(g)==2],'stars with both eclipses')
for lo,hi in((0,.1),(.1,.14),(.14,1)): show(t[t.wp.between(lo,hi)],f'eclipse {lo}-{hi} of the orbit')
show(t[t.wp<.14],'all under 0.14')
