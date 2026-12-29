"""R8512 (TIC 290159902): the narrow eclipses every 3.069 d beside its 3.00812-d pair, sector by sector, against the star's own slow wave.   python3 r8512.py > r8512-output.txt   (cubes of 13 sectors, 1 min the first time)  -> r8512.png"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../edge-on/unseen')
import numpy as np,pandas as pd,common as C,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
r=pd.read_csv(H+'../../../2026-12-29-fainter-pairs/host-stars.csv',header=None,skiprows=1,dtype=str);r=r[r[0]=='290159902'].iloc[0];S=(7,8,9,10,34,35,36,61,62,63,88,89,90);E=C.cubes([(290159902,s,float(r[2]),float(r[3])) for s in S],'r8512.pkl')
P,T=3.0081187,2233.80039;P2,T2=3.06899,1494.24;W=.25;L=[]
for s in S:
    t,y=(np.asarray(v,float) for v in E[(290159902,s)][:2]);k=np.isfinite(y)&(abs((t-T+P/2)%P-P/2)>.12)&(abs((t-T)%P-P/2)>.09);t,y=t[k],y[k]/np.median(y[k]);dt=np.median(np.diff(t));m=max(1,int(round(.0139/dt)));b=np.round(t/(m*dt));u,i=np.unique(b,return_inverse=True);n=np.bincount(i);t,y=np.bincount(i,t)/n,np.bincount(i,y)/n;L.append((s,t,y))
trap=lambda x,w,g=.7:np.clip((w-abs(x))/(w*g),0,1)
def stack(t,y,c):
    """light within W of each date in c, a straight line taken out of each stretch outside the middle 1.6 h"""
    X,F=[],[]
    for a in c:
        m=abs(t-a)<W;x=t[m]-a;o=abs(x)>.035
        if (x[o]<0).sum()<5 or (x[o]>0).sum()<5 or (~o).sum()<2: continue
        p=np.polyfit(x[o],y[m][o],2);X.append(x);F.append(y[m]-np.polyval(p,x))
    return (np.concatenate(X),np.concatenate(F),len(X)) if X else (np.array([]),)*2+(0,)
def dip(x,f,g=np.arange(-.03,.0301,.0005),w=.033):
    n=1.48*np.median(abs(f-np.median(f)));B=[]
    for d in g: A=np.c_[np.ones(len(x)),-trap(x-d,w)];k=abs(x-d)<.2;c=np.linalg.lstsq(A[k],f[k],rcond=None)[0];B.append((np.clip((f[k]-A[k]@c)/n,-5,5).__pow__(2).sum()+(~k).sum(),d,c[1]))
    B=np.array(B);i=B[:,0].argmin();q=B[:,0]<B[i,0]+1;return B[i,1],max(np.ptp(B[q,1])/2,.0007),B[i,2],n/np.sqrt((abs(x)<.02).sum())
def dates(t,P2,T2): return T2+P2*np.arange(np.ceil((t[0]-T2)/P2),np.floor((t[-1]-T2)/P2)+1)
if __name__=='__main__':
    rng=np.random.default_rng(2);R=[];Z=[]
    print('sector  eclipses  depth %   error   deepest of 200 other phases %')
    for s,t,y in L:
        x,f,n=stack(t,y,dates(t,P2,T2));
        if not n: print(f'  {s}: none clear of the other pair');continue
        d,e,h,sh=dip(x,f);G=[]
        for ph in rng.uniform(.04,.96,200):
            a,b,m=stack(t,y,dates(t,P2,T2+ph*P2))
            if m>=2: G.append(dip(a,b,np.array([0.]))[2])
        R.append((s,round((t.mean()-T2)/P2),d,e,h));Z.append((x,f));print(f'  {s:3d}     {n}      {100*h:5.2f}    {100*sh:4.2f}    {100*max(G):5.2f}')
    R=np.array(R)
    for _ in range(2): p=np.polyfit(R[:,1],R[:,2],1,w=1/np.hypot(R[:,3],.001))
    o=1440*(R[:,2]-np.polyval(p,R[:,1]));e=1440*np.hypot(R[:,3],.0008);print(f'period {P2+p[0]:.5f} d, epoch BTJD {T2+p[1]:.4f}; clock chi2 {((o/e)**2).sum():.0f} for {len(R)-2}');print('minutes off a straight clock: '+'  '.join(f's{int(a)} {b:+.0f}+-{c:.0f}' for a,b,c in zip(R[:,0],o,e)))
    f,a=plt.subplots(1,1,figsize=(8,4.6));x=np.concatenate([z[0]-d for z,d in zip(Z,R[:,2])]);y=np.concatenate([z[1] for z in Z]);a.plot(24*x,100*y,'.',ms=2,color='#9db8d6');b=np.arange(-6,6.01,.4);c=np.digitize(24*x,b);a.plot([(b[j-1]+b[j])/2 for j in range(1,len(b))],[100*np.median(y[c==j]) for j in range(1,len(b))],'o',color='#eb6834',ms=5);a.set_ylim(-6,3);a.set_xlabel('hours from the 3.069-day clock');a.set_ylabel('light, % off the slow wave');a.set_title(f"R8512's second set of eclipses, {len(R)} sectors, 2019-2025",loc='left',fontsize=11);[a.spines[k].set_visible(False) for k in('top','right')];f.tight_layout();f.savefig(H+'r8512.png',dpi=110)
