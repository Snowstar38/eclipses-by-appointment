"""TIC 405541872: how deep its 38-hour eclipse is from green to 4.6 um (ZTF g, r, i; NEOWISE W1, W2), with one trapezoid on the period of 158.88 d.
Run from the repository root:  python3 reviews/duet-findings/spherex/giant_colours.py   (after uncounted.py)"""
import sys,os;sys.argv=['x'];sys.path[:0]=['reviews/duet-findings/spherex','reviews/duet-findings/ztf']
import single_eclipses as S,uncounted as U,ztf_lc,numpy as np,pandas as pd,glob
from scipy.optimize import least_squares
t=U.table();r='T405541872';q=t.loc[r]
T0,P,Th=q['T0'],158.8815,37.76/24
def fit(tt,y,e):
    x=((tt-T0)/P+.5)%1-.5;x=x*P;k=abs(x)<4*Th;f=np.clip((.5-abs(x/Th))/.25,0,1);A=np.c_[np.ones(k.sum()),-f[k]];w=1/e[k];c,*_=np.linalg.lstsq(A*w[:,None],y[k]*w,rcond=None);C=np.linalg.inv((A*w[:,None]).T@(A*w[:,None]));res=(y[k]-A@c)/e[k];s=max(1,np.sqrt(np.mean(res**2)));return c[1]/c[0],C[1,1]**.5*s,(f[k]>.9).sum()
for z in ztf_lc.lightcurves(q.ra_deg,q.dec_deg):
    if len(z['t'])<30 or (abs((((np.array(z['t'])-T0)/P+.5)%1-.5)*P)<.3*Th).sum()<1: continue
    m=np.array(z['mag']);y=10**(-.4*(m-np.median(m)));e=np.full(len(y),1.48*np.median(abs(y-1)));print('ztf',z['filter'],len(y),np.median(m).round(2),'depth %.4f+-%.4f n%d'%fit(np.array(z['t'])+.0008,y,e))
W=pd.concat([pd.read_csv(p) for p in glob.glob(S.O+'unc-wise-*.csv')]).drop_duplicates();w=W[W.row_id==r]
for b in('w1','w2'):
    k=w[b+'mpro'].notna()&w[b+'sigmpro'].notna();m=w[b+'mpro'][k].values;y=10**(-.4*(m-np.median(m)));print(b,np.median(m),'depth %.4f+-%.4f n%d'%fit(w.btjd[k].values,y,w[b+'sigmpro'][k].values))
