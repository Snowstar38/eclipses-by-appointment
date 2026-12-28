"""does the edge of the hold move with the giant's own mass (FLAME), and does the spread of the free ones say mixture?"""
import os,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/'
h=pd.read_csv(H+'hold.csv');p=pd.read_csv(H+'hold-params.csv');d=h.merge(p.drop(columns='held'),on='source_id')
def fit(X,y,it=60,l=1e-6):
    X=np.c_[np.ones(len(X)),X];b=np.zeros(X.shape[1])
    for _ in range(it):
        q=1/(1+np.exp(-np.clip(X@b,-30,30)));H=X.T@(X*(q*(1-q))[:,None])+l*np.eye(len(b));b=b+np.linalg.solve(H,X.T@(y-q)-l*b)
    q=np.clip(1/(1+np.exp(-X@b)),1e-9,1-1e-9);return b,np.sqrt(np.diag(np.linalg.inv(H))),(y*np.log(q)+(1-y)*np.log(1-q)).sum()
z=lambda s:(s-s.mean())/s.std()
print(d.describe().loc[['50%'],['R','period','x','q','h','wave','mass_flame','radius_flame','mh_gspspec']])
d['m1']=d.mass_flame;y=d.held.values.astype(float)
lh=np.log(d.h);b0=fit(lh.values[:,None],y);print('h',b0)
# h with the real mass: fm fixed -> q from K1; x=(R/a) with a from M
fm=d.q**3/(1+d.q)**2*1.2      # as used: q=M2/1.2 at mean sin i
q=np.full(len(d),.5)
for _ in range(100): q=(fm/d.m1*(1+q)**2)**(1/3)
a_ratio=((d.m1*(1+q))/(1.2*(1+d.q)))**(1/3);d['h2']=d.x/a_ratio*q**(1/3);print('median q change',np.median(q/d.q))
b1=fit(np.log(d.h2).values[:,None],y);print('h with FLAME masses',b1)
Rr=d.radius_flame/d.R;print('radius ratio',Rr.quantile([.16,.5,.84]).values);d['h3']=d.h2*Rr;print('and FLAME radii',fit(np.log(d.h3).values[:,None],y)[2])
for nm,v in(('log mass',np.log(d.m1)),('[M/H]',d.mh_gspspec.fillna(.18)),('|[M/H]-.18|',(d.mh_gspspec.fillna(.18)-.18).abs()),('log R',np.log(d.R)),('log P',np.log(d.period)),('ecc',d.eccentricity),('G',d.g)):
    for hh in('h','h2'):
        b=fit(np.c_[np.log(d[hh]),v],y);print(f'{nm:12s}{hh} coef {b[0][2]:+.2f} +- {b[1][2]:.2f}  dlnL {b[2]-(b0 if hh=="h" else b1)[2]:+.2f}')
for lo,hi in((0,1.15),(1.15,1.45),(1.45,1.9),(1.9,9)):
    k=d[(d.m1>=lo)&(d.m1<hi)];b=fit(np.log(k.h2).values[:,None],k.held.values.astype(float));print(f'M {lo}-{hi} n {len(k)} free {(~k.held).sum()} edge {np.exp(-b[0][0]/b[0][1]):.3f} slope {b[0][1]:.1f}')
