"""TIC 254293344: its deep and shallow eclipses in TESS's full-frame images of sectors 2, 29, 96 and 107, timed with one shape a kind; the period that carries both.  python3 t254293344.py > t254293344-output.txt"""
import numpy as np,common as C
from scipy.optimize import minimize
D=C.cubes([(254293344,s,354.63864,-24.47236) for s in(2,29,96,107)],'t254293344.pkl');L={}
for (k,s),v in D.items():
    if k==254293344: L[s]=(np.asarray(v[0]),np.asarray(v[1],float))
print('light on each date (BTJD, half-hour or finer points within 0.6 d; none = no data)')
def trap(x,w,g): return np.clip((w-abs(x))/(w*g),0,1)
def fit(s,c,w,g,h=.7):
    t,y=L[s];m=abs(t-c)<h;t,y=t[m]-c,y[m]
    if m.sum()<8: return None
    B=[]
    for d in np.arange(-.25,.2501,.002):
        z=np.mean([trap(t-d+u,w,g) for u in(-.007,0,.007)],0);A=np.c_[np.ones(len(t)),t,t*t,-z];p,*_=np.linalg.lstsq(A,y,rcond=None);B.append((((y-A@p)**2).sum(),d,p[3]/p[0]))
    B=np.array(B);i=B[:,0].argmin();n=m.sum();v=B[i,0]/(n-6);q=B[:,0]<B[i,0]+v;return c+B[i,1],max(np.ptp(B[q,1])/2,.001),B[i,2],n,B[:,0].min()/((y-np.polyval(np.polyfit(t,y,2),t))**2).sum()
K={'deep':[(29,2102.67),(96,3915.07),(107,4268.70)],'shallow':[(2,1360.28),(29,2111.84),(96,3924.32)]};W={}
for n,E in K.items():
    b=min(((sum(fit(s,c,w,g)[4] for s,c in E),w,g) for w in np.arange(.1,.45,.025) for g in(.3,.5,.7,1.)));W[n]=b[1:];O=[fit(s,c,*b[1:]) for s,c in E]
    print(f'{n}: half-length {b[1]*24:.1f} h, slope share {b[2]}')
    for (s,_),o in zip(E,O): print(f'  sector {s}: {o[0]:.4f} +- {o[1]:.4f}, depth {100*o[2]:.2f}%, {o[3]} points')
    t=np.array([o[0] for o in O]);N=np.round((t-t[0])/44.205);p=np.polyfit(N,t,1);print(f'  period {p[0]:.5f} d, epoch {p[1]:.4f}, turns {N.astype(int).tolist()}, off the line {np.round((t-np.polyval(p,N))*1440,1).tolist()} min');K[n]=(p,)
print('every date these clocks give in the four sectors:')
for n in K:
    p=K[n][0]
    for s in L:
        a,b=L[s][0].min(),L[s][0].max()
        for j in range(-60,80):
            x=np.polyval(p,j)
            if a-.3<x<b+.3: o=fit(s,x,*W[n]);print(f'  {n} sector {s} {x:.2f}: '+(f'{100*o[2]:.2f}% at {o[0]-x:+.3f} d, {(abs(L[s][0]-x)<.15).sum()} points within 0.15 d' if o else f'no light ({(abs(L[s][0]-x)<.15).sum()} points)'))
