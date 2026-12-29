"""R8512 (TIC 290159902): is the 3.069-d signal beside its 3.00812-d eclipses a second eclipsing pair, or the turning of a spotted star?   python3 r8512.py > r8512-output.txt   (cubes of 13 sectors, 1 min the first time)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../edge-on/unseen')
import numpy as np,pandas as pd,common as C
r=pd.read_csv(H+'../../../2026-12-29-fainter-pairs/host-stars.csv',header=None,skiprows=1,dtype=str);r=r[r[0]=='290159902'].iloc[0];S=(7,8,9,10,34,35,36,61,62,63,88,89,90);E=C.cubes([(290159902,s,float(r[2]),float(r[3])) for s in S],'r8512.pkl')
P,T=3.0081187,2233.80039;print('sector: best period of what the eclipses leave (2.7-3.4 d), swing of one smooth wave, chi2 left by the wave (one and two harmonics) and by a 0.2-d eclipse at the same period, points')
for s in S:
    t,y=(np.asarray(v,float) for v in E[(290159902,s)][:2]);k=np.isfinite(y)&(abs((t-T+P/2)%P-P/2)>.12)&(abs((t-T)%P-P/2)>.12);t,y=t[k],y[k]/np.median(y[k])
    for _ in range(2): k=abs(y-np.median(y))<5*1.48*np.median(abs(y-np.median(y)));t,y=t[k],y[k]
    n=1.48*np.median(abs(np.diff(y)))/1.41;x=(t-t.mean())/14
    seg=np.cumsum(np.r_[0,np.diff(t)>.5]);base=[(seg==g)*x**i for g in np.unique(seg) for i in range(4) if (seg==g).sum()>50];ok=np.isin(seg,[g for g in np.unique(seg) if (seg==g).sum()>50]);B=np.array(base).T[ok];tt,yy=t[ok],y[ok]
    def c2(Z): A=np.c_[B,Z];p=np.linalg.lstsq(A,yy,rcond=None)[0];return ((yy-A@p)**2).sum()/n**2,p
    h=lambda p,m:np.array([f(2*np.pi*i*tt/p) for i in range(1,m+1) for f in(np.sin,np.cos)]).T
    G=np.arange(2.7,3.4,.01);W=[c2(h(p,2))[0] for p in G];p=G[int(np.argmin(W))];c0=c2(np.zeros((len(tt),1)))[0];w1,q=c2(h(p,1))
    bx=min(c2(-np.clip((.1-abs((tt-u+p/2)%p-p/2))/.05,0,1)[:,None])[0] for u in np.arange(0,p,.05));print(f'  {s}: {p:.2f} d, +-{100*np.hypot(*q[-2:]):.2f}%, improvement over none: wave {c0-w1:.0f} and {c0-min(W):.0f}, eclipse {c0-bx:.0f}; {len(tt)}')
