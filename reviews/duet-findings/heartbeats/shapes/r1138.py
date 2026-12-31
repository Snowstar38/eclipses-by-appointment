"""R1138's eleventh wave dies away: main eclipse, tide and waves sector by sector, and the waves' own rate -> r1138-output.txt, r1138.csv (20 s, after placed.py)"""
import ringing as R,shapes as K,numpy as np,pandas as pd
h=K.h;r='R1138';q=R.p.loc[r];f=open(K.H+'r1138-output.txt','w');P,T0=q.P,q['T0'];O=[]
def say(*a): print(*a);print(*a,file=f)
def sect(ap):
    S=[]
    for v in h.sect(r,cad=10): t=v[1];y=v[2+ap];S.append((v[0],t,1e3*(y/np.median(y)-1)))
    return S
def base(t,h2=.05):
    x=((t-T0)/P+.5)%1-.5;m,r3,p2=K.shape(x,q.e,np.radians(q.w));u=(t-t.mean())/13;g=np.floor((np.searchsorted(np.flatnonzero(np.diff(t)>.4)+1,np.arange(len(t)),side='right')));B=[]
    for j in np.unique(g):
        k=g==j
        if k.sum()>150: z=np.zeros((len(t),3));z[k]=np.c_[u[k]**0,u[k],u[k]**2];B.append(z)
    return x,np.c_[m,r3,np.cos(2*np.pi*x),np.sin(2*np.pi*x)],np.hstack(B)
def solve(V,y,w):
    for _ in range(5): c=np.linalg.lstsq(V[w],y[w],rcond=None)[0];e=y-V@c;sd=1.48*np.median(abs(e[w]));w=w&(abs(e)<4*sd)
    return c,e,sd,w
for ap in(0,1):
    say('aperture',(1.6,2.6)[ap],'px: sector, date, eclipse, tide peak to trough, waves of 11 (place in a beat), the strongest other between 3 and 20 a turn, rest (ppt)')
    D=sect(ap)
    for s,t,y in D:
        x,B,Z=base(t);w=(abs(x)>.045)&Z.any(1);w11=lambda n:np.c_[np.cos(2*np.pi*n*(t-T0)/P),np.sin(2*np.pi*n*(t-T0)/P)]
        c,e,sd,k=solve(np.c_[w11(11),B,Z],y,w);G=np.arange(3,20,.05);A=[np.hypot(*np.linalg.lstsq(w11(n)[k],e[k],rcond=None)[0]) for n in G];j=int(np.argmax(A))
        i=(abs(x)<.004);full=np.c_[w11(11),B,Z]@c;dep=np.median((full-y)[i]) if i.sum()>2 else np.nan;T=np.ptp((np.c_[B[:,:2]]@c[2:4])[k])
        err=1.3*sd/np.sqrt(k.sum()/ (P/11/4/np.median(np.diff(t))));a=np.hypot(c[0],c[1]);ph=np.arctan2(c[1],c[0])/2/np.pi;say(f'  {s:3d} {2020+(t.mean()-1842.5)/365.25:.2f}  {dep:5.1f}  {T:4.1f}  {a:.2f} +- {err:.2f} @{ph:+.3f}   {G[j]:.2f}: {A[j]:.2f}   {sd:.2f}')
        if ap==0: O.append((s,round(t.mean(),1),round(dep,1),round(T,1),round(a,3),round(err,3),round(ph,3),round(G[j],2),round(A[j],2)))
    if ap==0:
        for S in((10,11),(10,11,37),(99,100,101)):
            E=[]
            for s,t,y in D:
                if s in S: x,B,Z=base(t);c,e,sd,k=solve(np.c_[B,Z],y,(abs(x)>.045)&Z.any(1));E.append((s,t[k],e[k],sd))
            g=np.arange(10.9,11.1,.0002);A=R.amp(E,g/P);j=int(np.argmax(A));k=A>A.max()*.99;say('  freed rate, sectors',*S,f'{g[j]:.4f} a turn, {A[j]:.2f} ppt')
pd.DataFrame(O,columns='sector btjd eclipse_ppt tide_ppt wave11_ppt err place other_rate other_ppt'.split()).to_csv(K.H+'r1138.csv',index=False)
# has the orbit's shape turned?  the tide's shape alone, sectors grouped by date
say('shape fitted by date: e, omega')
L=h.sect(r,cad=30)
for S in((10,11),(37,),(64,),(99,),(100,101)):
    x,y,sg,hw=K.fold(r,[v for v in L if v[0] in S]);c11=np.c_[np.cos(22*np.pi*x),np.sin(22*np.pi*x)];b=K.fit(x,y,sg,hw,np.arange(.2,.5,.01),np.arange(70,160,3))
    V=K.cols(x,b[1],np.radians(b[2]),hw)[0];a=np.linalg.lstsq(np.c_[V,c11],y,rcond=None)[0];b=K.fit(x,y-c11@a[-2:],sg,hw,np.arange(.2,.5,.01),np.arange(70,160,3));say('  ',*S,f'e {b[1]:.2f} omega {b[2]:.0f}')
# a wave driven at a fixed beat and drifting off its star's own: size A0 cos(d), place moved by d
w=pd.DataFrame(O,columns='s t dep T a e ph o oa'.split());z=w.a*np.exp(2j*np.pi*w.ph);g=lambda k:z[k].mean();A=[g(w.s.isin(k)) for k in((10,11),(37,),(64,))];d=[np.degrees(np.angle(A[0]/v)) for v in A]
B=min(((abs(abs(A[1])/abs(A[0])-np.cos(np.radians(a+d[1]))/np.cos(np.radians(a)))),a) for a in np.arange(-40,60,.5))[1]
say(f'place moved by {d[1]:.0f} deg to 2021 and {d[2]:.0f} to 2023; resonance curve through 2019 and 2021 (2019 at {B:.0f} deg from its top) asks for {np.degrees(np.arccos(min(1,abs(A[2])/abs(A[0])*np.cos(np.radians(B)))))-B:.0f} in 2023 from its size')
