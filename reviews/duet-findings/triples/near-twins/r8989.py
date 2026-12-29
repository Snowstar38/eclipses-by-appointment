"""R8989 (TIC 315120717): two eclipsing pairs with nearly the same period in one point of light.  Each sector's eclipses of a kind are timed together with one shape a kind.
python3 r8989.py > r8989-output.txt   (cubes of sectors 8, 9, 35, 89; 1 min the first time)  -> r8989.csv, r8989.png"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../edge-on/unseen')
import numpy as np,common as C
TIC=315120717
import pandas as pd
r=pd.read_csv(H+'../../../2026-12-29-fainter-pairs/host-stars.csv',header=None,skiprows=1,dtype=str);r=r[r[0]==str(TIC)].iloc[0];RA,DE=float(r[2]),float(r[3])
E=C.cubes([(TIC,s,RA,DE) for s in(8,9,35,89)],'r8989.pkl');L={}
for (k,s),v in E.items():
    t,f=C.clean(np.asarray(v[0],float),np.asarray(v[1],float),4.);g=np.isfinite(f)
    if s==8: g&=(t<1529)|(t>1536.3)
    if s==9: g&=((t>1545)&(t<1555.6))|(t>1558.8)
    if s==35: g&=(t<2265.8)|(t>2272)
    L[s]=(t[g],f[g],1.48*np.median(abs(np.diff(f[g])))/1.41)
K={'A main':(5.6822073,1556.55994,.085),'B main':(5.69166,1554.753,.14)}      # period, date, half-length
def fold(P,T,own):       # what is left once the main eclipses are cut out, folded: where are the faint ones?
    x=np.concatenate([L[s][0] for s in L]);y=np.concatenate([L[s][1] for s in L]);k=np.ones(len(x),bool)
    for n,(p,t0,w) in K.items(): k&=abs((x-t0+p/2)%p-p/2)>1.25*w
    ph=((x-T)/P)%1;return ph[k],y[k]
def trap(x,w,g): return np.clip((w-abs(x))/(w*g),0,1)
def group(s,P,T,w,g,span):
    """one shift and one depth for all eclipses of a kind in a sector"""
    t,f,n=L[s];j=np.round((t-T)/P);x=t-T-j*P;m=abs(x)<3*w;t,f,j,x=t[m],f[m],j[m],x[m];J=[u for u in np.unique(j) if (abs(x[j==u])<w).sum()>3 and (x[j==u]<-w).sum()>3 and (x[j==u]>w).sum()>3];k=np.isin(j,J);t,f,j,x=t[k],f[k],j[k],x[k]
    if not J: return None
    B=[];b=[(j==u).astype(float) for u in J]
    for d in np.arange(-span,span+1e-9,.001): A=np.array(b+[-trap(x-d,w,g)]).T;p=np.linalg.lstsq(A,f,rcond=None)[0];B.append((((f-A@p)**2).sum()/n**2,d,p[-1]))
    B=np.array(B);i=B[:,0].argmin();v=B[i,0]/max(len(x)-len(J)-2,1);q=B[:,0]<B[i,0]+max(v,1);u=np.mean(J);return T+np.round(u)*P+B[i,1],np.ptp(B[q,1])/2,B[i,2],len(J),B[i,0],abs(B[i,1])>span-.002,np.round(u)
print('faint eclipses: fold of what the main ones leave, deepest places (turns after the main eclipse)')
for n,(P,T,w) in list(K.items()):
    ph,y=fold(P,T,n);c=np.arange(0,1,.0025);m=np.array([np.median(y[abs((ph-u+.5)%1-.5)<.008]) if (abs((ph-u+.5)%1-.5)<.008).sum()>20 else 1 for u in c]);i=np.argsort(m)[:1][0];print(f'  {n}: {c[i]:.3f}, {100*(1-m[i]):.2f}%');K[n[0]+' faint']=(P,T+c[i]*P,{'A':.1,'B':.12}[n[0]])
O=[]
for n,(P,T,w0) in K.items():
    F=lambda w,g:[group(s,P,T,w,g,.12) for s in L];b=min(((sum(z[4] for z in F(w,g) if z),w,g) for w in w0*np.array([.7,.85,1,1.2,1.4]) for g in(.5,.75,1.)));Z=F(*b[1:])
    for s,z in zip(L,Z):
        if z: O.append((n,s,z[6],round(z[0],4),round(max(z[1],.0007),4),round(z[2],4),z[3]))
O=pd.DataFrame(O,columns='kind sector turn btjd err depth eclipses'.split());O.to_csv(H+'r8989.csv',index=False)
for n,g in O.groupby('kind',sort=False):
    p,c=np.polyfit(g.turn,g.btjd,1,w=1/g.err,cov='unscaled');x=(g.btjd-np.polyval(p,g.turn))/g.err;print(f'{n}: P {p[0]:.6f} +- {c[0,0]**.5:.6f}, depth {100*np.average(g.depth):.2f}%, off a straight clock (min) '+' '.join(f'{a:+.1f}+-{b:.1f}' for a,b in zip(1440*(g.btjd-np.polyval(p,g.turn)),1440*g.err))+f', chi2 {(x**2).sum():.1f} for {len(g)-2}')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
f,a=plt.subplots(1,3,figsize=(14,3.9));C1,C2='#1f5fa8','#c8641b'
for x,n,c in zip(a,('A','B'),(C1,C2)):
    P,T,w=K[n+' main'];O_=[k for k in K if k[0]!=n];t=np.concatenate([L[s][0] for s in L]);y=np.concatenate([L[s][1] for s in L]);k=np.ones(len(t),bool)
    for m in O_: p,t0,h=K[m];k&=abs((t-t0+p/2)%p-p/2)>1.3*h
    ph=((t[k]-T)/P+.25)%1-.25;g=np.arange(-.25,.75,.004);x.plot(ph,100*y[k],'.',color='#ccc',ms=1.5);x.plot(g,[100*np.median(y[k][abs(ph-u)<.002]) if (abs(ph-u)<.002).sum()>3 else np.nan for u in g],color=c,lw=1.6);x.set_ylim(92,101.5);x.set_xlabel('turns');x.set_title({'A':'one pair: 5.68223 days','B':'the other: 5.69162 days'}[n],fontsize=11)
a[0].set_ylabel('light, %');Y=lambda t:2000+(np.asarray(t)+2457000-2451545)/365.25
A,B=[O[O.kind==n+' main'] for n in 'AB'];d=(B.btjd.values-A.btjd.values);a[2].plot(Y(A.btjd),d,'o',color='#222',ms=8);z=np.array([1450,3900]);q=np.polyfit(A.btjd,d,1);a[2].plot(Y(z),np.polyval(q,z),color='#2a8f5a',lw=2);a[2].set_ylabel('days from one pair\'s eclipse to the other\'s');a[2].set_title('They slip past each other once in 9.4 years',fontsize=11)
for x in a: x.spines[['top','right']].set_visible(False)
f.tight_layout();f.savefig(H+'r8989.png',dpi=110)
